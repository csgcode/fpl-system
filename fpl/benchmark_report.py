"""`fpl benchmark report`: our rounds 1..N against the stored cohort of round N.

Read-only. Group figures come from data/benchmark; ours from our own cached
entry history and picks in data/raw (the stored benchmark copy fills a round
data/raw lacks); points per player from the final event-live snapshots in
data/raw; names and prices from the gw N bootstrap in data/raw (the last
snapshot before round N's deadline).

Monitoring only: the decision pipeline never reads this report or its data.
"""

from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import Counter
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fpl.benchmark import (
    GROUPS,
    BenchmarkStore,
    Cohort,
    HistoryRound,
    ManagerHistory,
    ManagerPicks,
)
from fpl.models import Bootstrap, EventLive
from fpl.store import SnapshotStore

POSITIONS = {1: "GKP", 2: "DEF", 3: "MID", 4: "FWD"}
EXPENSIVE_TENTHS = 100
THRESHOLDS = (60, 90)
TOP_LABEL = ("selected on their results, so luck-selected: an upper bound on what "
             "good play earns, not a sample of good play")

_GW_DIR = re.compile(r"^gw(\d+)$")


@dataclass(frozen=True)
class ManagerSeason:
    entry: int
    history: dict[int, HistoryRound]
    picks: dict[int, ManagerPicks]

    def complete(self, last: int) -> bool:
        rounds = range(1, last + 1)
        return all(m in self.history for m in rounds) and all(m in self.picks for m in rounds)


@dataclass(frozen=True)
class ReportInputs:
    round: int
    cohort: Cohort
    groups: dict[str, list[ManagerSeason]]
    us: ManagerSeason | None
    us_sources: str
    live: dict[int, dict[int, int]]
    names: dict[int, str]
    prices: dict[int, int] | None


# --- arithmetic --------------------------------------------------------------------


def summary(values: Sequence[float]) -> dict[str, Any]:
    if not values:
        return {"mean": None, "median": None, "n": 0}
    return {"mean": round(statistics.fmean(values), 2),
            "median": round(float(statistics.median(values)), 2), "n": len(values)}


def captain_points(picks: ManagerPicks, live: dict[int, int]) -> int:
    """The armband's points after the vice rule: the API's multiplier already
    moves the armband to the vice when the captain does not play."""
    return sum(live.get(p.element, 0) * p.multiplier for p in picks.picks if p.multiplier >= 2)


def rebuilt_points(picks: ManagerPicks, live: dict[int, int]) -> int:
    """Round points before hits, from the picks' multipliers (automatic subs
    and a bench boost are already reflected in them)."""
    return sum(live.get(p.element, 0) * p.multiplier for p in picks.picks)


def build_report(inputs: ReportInputs) -> dict[str, Any]:
    n = inputs.round
    rounds = range(1, n + 1)
    complete = {g: [m for m in inputs.groups[g] if m.complete(n)] for g in GROUPS}
    us = inputs.us

    def per_group(fn: Callable[[ManagerSeason], float]) -> dict[str, Any]:
        return {g: summary([fn(m) for m in complete[g]]) for g in GROUPS}

    def gross(m: ManagerSeason) -> int:
        return sum(m.history[r].points for r in rounds)

    doc: dict[str, Any] = {
        "round": n,
        "cohort": {"source": inputs.cohort.source,
                   "collected_at": inputs.cohort.collected_at.isoformat()},
        "groups": {
            g: {"positions": list(inputs.cohort.windows[g]), "size": len(inputs.groups[g]),
                "complete": len(complete[g])}
            for g in GROUPS
        } | {"us": {"entry": us.entry if us else None, "sources": inputs.us_sources}},
    }

    doc["points"] = {
        "rounds": [
            {"round": r, "us": _us_round(us, r, lambda h: h.points)}
            | {g: summary([m.history[r].points for m in inputs.groups[g] if r in m.history])
               for g in GROUPS}
            for r in rounds
        ],
        "gross": {"us": gross(us) if us and us.complete(n) else None} | per_group(gross),
        "net": {"us": _us_round(us, n, lambda h: h.total_points)}
        | per_group(lambda m: m.history[n].total_points),
    }

    def at_least(m: ManagerSeason, floor: int) -> int:
        return sum(1 for r in rounds if m.history[r].points >= floor)

    doc["thresholds"] = {
        "us": {f"{t}+": at_least(us, t) for t in THRESHOLDS} if us and us.complete(n) else None,
    } | {g: {f"{t}+": summary([at_least(m, t) for m in complete[g]]) for t in THRESHOLDS}
         for g in GROUPS}

    doc["captaincy"] = _captaincy(inputs, complete)
    doc["chips"] = {"rounds": [
        {"round": r, "us": us.picks[r].active_chip if us and r in us.picks else None}
        | {g: dict(sorted(Counter(m.picks[r].active_chip for m in inputs.groups[g]
                                  if r in m.picks and m.picks[r].active_chip).items()))
           for g in GROUPS}
        for r in rounds
    ]}

    def hit_cost(m: ManagerSeason) -> int:
        return sum(m.history[r].event_transfers_cost for r in rounds)

    def hit_rounds(m: ManagerSeason) -> int:
        return sum(1 for r in rounds if m.history[r].event_transfers_cost > 0)

    def transfers(m: ManagerSeason) -> int:
        return sum(m.history[r].event_transfers for r in rounds)

    def bench(m: ManagerSeason) -> int:
        return sum(m.history[r].points_on_bench for r in rounds)

    def autosubs(m: ManagerSeason) -> int:
        return sum(len(m.picks[r].automatic_subs) for r in rounds)

    us_full = us is not None and us.complete(n)
    doc["hits"] = {
        "us": ({"cost": hit_cost(us), "rounds": hit_rounds(us), "transfers": transfers(us)}
               if us_full else None),
    } | {g: {"cost": summary([hit_cost(m) for m in complete[g]]),
             "rounds": summary([hit_rounds(m) for m in complete[g]]),
             "transfers": summary([transfers(m) for m in complete[g]])} for g in GROUPS}
    doc["bench"] = {
        "us": {"points_on_bench": bench(us), "autosubs": autosubs(us)} if us_full else None,
    } | {g: {"points_on_bench": summary([bench(m) for m in complete[g]]),
             "autosubs": summary([autosubs(m) for m in complete[g]])} for g in GROUPS}

    doc["spend"] = _spend(inputs, complete) if inputs.prices is not None else None
    doc["value"] = {
        "us": ({"value": us.history[n].value / 10, "bank": us.history[n].bank / 10}
               if us and n in us.history else None),
    } | {g: {"value": summary([m.history[n].value / 10 for m in complete[g]]),
             "bank": summary([m.history[n].bank / 10 for m in complete[g]])} for g in GROUPS}
    doc["reconciliation"] = _reconcile(inputs)
    return doc


def _us_round(us: ManagerSeason | None, r: int, field: Callable[[HistoryRound], int]):
    return field(us.history[r]) if us and r in us.history else None


def _captaincy(inputs: ReportInputs, complete: dict[str, list[ManagerSeason]]) -> dict[str, Any]:
    rounds = range(1, inputs.round + 1)
    us = inputs.us
    rows = []
    for r in rounds:
        live = inputs.live.get(r)
        row: dict[str, Any] = {"round": r, "us": None}
        if us and r in us.picks:
            armband = next(p.element for p in us.picks[r].picks if p.is_captain)
            row["us"] = {"captain": inputs.names.get(armband, str(armband)),
                         "points": captain_points(us.picks[r], live) if live else None}
        for g in GROUPS:
            with_picks = [m.picks[r] for m in inputs.groups[g] if r in m.picks]
            armbands = Counter(next(p.element for p in pk.picks if p.is_captain)
                               for pk in with_picks)
            most = (min(armbands.items(), key=lambda kv: (-kv[1], kv[0])) if armbands else None)
            row[g] = {
                "mean_points": (summary([captain_points(pk, live) for pk in with_picks])["mean"]
                                if live else None),
                "most_captained": ({"name": inputs.names.get(most[0], str(most[0])),
                                    "share": round(most[1] / len(with_picks), 3)}
                                   if most else None),
            }
        rows.append(row)
    scored = [r for r in rounds if r in inputs.live]

    def season(m: ManagerSeason) -> int:
        return sum(captain_points(m.picks[r], inputs.live[r]) for r in scored)

    return {
        "rounds": rows,
        "season_rounds": scored,
        "season": {"us": season(us) if us and us.complete(inputs.round) else None}
        | {g: summary([season(m) for m in complete[g]]) for g in GROUPS},
    }


def _spend(inputs: ReportInputs, complete: dict[str, list[ManagerSeason]]) -> dict[str, Any]:
    prices = inputs.prices or {}
    n = inputs.round

    def spend(picks: ManagerPicks) -> dict[str, float]:
        by_position = {name: 0 for name in POSITIONS.values()}
        for p in picks.picks:
            by_position[POSITIONS[p.element_type]] += prices.get(p.element, 0)
        out = {k: v / 10 for k, v in by_position.items()}
        out["total"] = sum(by_position.values()) / 10
        out["10m_plus"] = sum(1 for p in picks.picks if prices.get(p.element, 0) >= EXPENSIVE_TENTHS)
        return out

    us = inputs.us
    doc: dict[str, Any] = {"us": spend(us.picks[n]) if us and n in us.picks else None}
    for g in GROUPS:
        rows = [spend(m.picks[n]) for m in complete[g]]
        doc[g] = {k: summary([row[k] for row in rows])
                  for k in (*POSITIONS.values(), "total", "10m_plus")}
    unpriced = sorted({p.element for m in _everyone(inputs) if n in m.picks
                       for p in m.picks[n].picks if p.element not in prices})
    doc["unpriced"] = unpriced
    return doc


def _everyone(inputs: ReportInputs) -> Iterable[ManagerSeason]:
    for g in GROUPS:
        yield from inputs.groups[g]
    if inputs.us:
        yield inputs.us


def _reconcile(inputs: ReportInputs) -> dict[str, Any]:
    checked = matched = 0
    mismatches = []
    for m in _everyone(inputs):
        for r, picks in sorted(m.picks.items()):
            if r > inputs.round or r not in m.history or r not in inputs.live:
                continue
            checked += 1
            rebuilt = rebuilt_points(picks, inputs.live[r])
            if rebuilt == m.history[r].points:
                matched += 1
            else:
                mismatches.append({"entry": m.entry, "round": r,
                                   "history": m.history[r].points, "rebuilt": rebuilt})
    return {"checked": checked, "matched": matched, "mismatches": mismatches}


# --- loading -------------------------------------------------------------------------


def load_inputs(raw_root: Path, root: Path, n: int, entry_file: Path) -> ReportInputs:
    store = BenchmarkStore(root)
    cohort = store.cohort(n)
    if cohort is None:
        raise ValueError(f"no benchmark cohort for round {n} under {root}: run "
                         f"`python -m fpl benchmark collect --round {n}` first")
    groups = {g: [_stored_season(store, m.entry, n) for m in cohort.in_group(g)] for g in GROUPS}
    team_id = _team_id(entry_file)
    us, sources = (None, f"no team_id in {entry_file}")
    if team_id is not None:
        us, sources = _our_season(raw_root, store, team_id, n)
    names, prices = _round_bootstrap(raw_root, n)
    return ReportInputs(round=n, cohort=cohort, groups=groups, us=us, us_sources=sources,
                        live=_live_points(raw_root, n), names=names, prices=prices)


def _stored_season(store: BenchmarkStore, entry: int, n: int) -> ManagerSeason:
    history = store.history(entry)
    picks = {r: p for r in range(1, n + 1) if (p := store.picks(entry, r)) is not None}
    return ManagerSeason(entry, {k: v for k, v in (history.by_round() if history else {}).items()
                                 if k <= n}, picks)


def _team_id(entry_file: Path) -> int | None:
    if not entry_file.is_file():
        return None
    value = json.loads(entry_file.read_text(encoding="utf-8")).get("team_id")
    if value is not None and not isinstance(value, int):
        raise ValueError(f"{entry_file}: team_id must be an integer or null")
    return value


def _gw_dirs(raw_root: Path) -> list[int]:
    if not raw_root.is_dir():
        return []
    return sorted((int(m.group(1)) for d in raw_root.iterdir()
                   if (m := _GW_DIR.match(d.name))), reverse=True)


def _our_season(raw_root: Path, store: BenchmarkStore, team_id: int,
                n: int) -> tuple[ManagerSeason, str]:
    raw = SnapshotStore(raw_root)
    gws = _gw_dirs(raw_root)
    history_gw = next((g for g in gws if raw.exists(g, f"entry-history-{team_id}")), None)
    if history_gw is not None:
        history = ManagerHistory.model_validate(raw.load(history_gw, f"entry-history-{team_id}"))
        history_source = f"history from data/raw gw{history_gw}"
    else:
        history = store.history(team_id) or ManagerHistory(current=())
        history_source = "history from the benchmark store"
    picks: dict[int, ManagerPicks] = {}
    from_raw, from_store = [], []
    for r in range(1, n + 1):
        name = f"picks-{team_id}-e{r}"
        gw = next((g for g in gws if raw.exists(g, name)), None)
        if gw is not None:
            picks[r] = ManagerPicks.model_validate(raw.load(gw, name))
            from_raw.append(r)
        elif (stored := store.picks(team_id, r)) is not None:
            picks[r] = stored
            from_store.append(r)
    sources = (f"{history_source}; picks of rounds {_ranges(from_raw)} from data/raw, "
               f"{_ranges(from_store)} from the benchmark store")
    rounds = {k: v for k, v in history.by_round().items() if k <= n}
    return ManagerSeason(team_id, rounds, picks), sources


def _ranges(values: list[int]) -> str:
    if not values:
        return "none"
    parts, start, prev = [], values[0], values[0]
    for v in values[1:] + [None]:
        if v is not None and v == prev + 1:
            prev = v
            continue
        parts.append(f"{start}" if start == prev else f"{start}-{prev}")
        if v is not None:
            start = prev = v
    return ",".join(parts)


def _live_points(raw_root: Path, n: int) -> dict[int, dict[int, int]]:
    raw = SnapshotStore(raw_root)
    gws = _gw_dirs(raw_root)
    live: dict[int, dict[int, int]] = {}
    for r in range(1, n + 1):
        name = f"event-live-e{r}"
        source = next((g for g in [r + 1, *gws] if raw.is_final(g, name)), None)
        if source is not None:
            stats = EventLive.model_validate(raw.load(source, name)).by_id()
            live[r] = {element: s.total_points for element, s in stats.items()}
    return live


def _round_bootstrap(raw_root: Path, n: int) -> tuple[dict[int, str], dict[int, int] | None]:
    raw = SnapshotStore(raw_root)
    if not raw.exists(n, "bootstrap"):
        return {}, None
    bootstrap = Bootstrap.model_validate(raw.load(n, "bootstrap"))
    return ({p.id: p.web_name for p in bootstrap.elements},
            {p.id: p.now_cost for p in bootstrap.elements})


# --- output ----------------------------------------------------------------------------


def run(raw_root: Path, root: Path, args: argparse.Namespace) -> int:
    entry_file = args.entry_file or raw_root.parent / "entry.json"
    doc = build_report(load_inputs(raw_root, root, args.round, entry_file))
    if args.format == "json":
        print(json.dumps(doc, indent=1))
    else:
        print_table(doc)
    return 0


def _num(value: Any, digits: int = 1) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def _mm(cell: dict[str, Any] | None, digits: int = 1) -> str:
    """mean/median of a summary cell."""
    if not cell or cell["n"] == 0:
        return "-"
    return f"{_num(cell['mean'], digits)}/{_num(cell['median'], digits)}"


def _counts(counts: dict[str, int]) -> str:
    return ", ".join(f"{chip} {k}" for chip, k in counts.items()) or "-"


def print_table(doc: dict[str, Any]) -> None:
    n = doc["round"]
    groups = doc["groups"]
    top, control = groups["top"], groups["control"]
    print(f"benchmark report, rounds 1-{n}; cohort recorded after round {n} "
          f"(source {doc['cohort']['source']}, collected {doc['cohort']['collected_at']})")
    print("monitoring only: never an input to player, transfer, captain or chip decisions")
    print(f"top: overall positions {top['positions'][0]}-{top['positions'][1]} after round {n}, "
          f"n={top['size']} (complete {top['complete']}) — {TOP_LABEL}")
    print(f"control: overall positions {control['positions'][0]}-{control['positions'][1]}, "
          f"n={control['size']} (complete {control['complete']})")
    print(f"us: entry {groups['us']['entry']} ({groups['us']['sources']})")
    print("cells are mean/median over each group; totals over managers with every round")

    print("\npoints per round (before hits)")
    print(f"{'round':>5}  {'us':>5}  {'top':>13}  {'control':>13}")
    for row in doc["points"]["rounds"]:
        print(f"{row['round']:>5}  {_num(row['us']):>5}  {_mm(row['top']):>13}  "
              f"{_mm(row['control']):>13}")
    for label in ("gross", "net"):
        cells = doc["points"][label]
        print(f"{label:>5}  {_num(cells['us']):>5}  {_mm(cells['top']):>13}  "
              f"{_mm(cells['control']):>13}")

    print("\nrounds at or above a score")
    for t in THRESHOLDS:
        key = f"{t}+"
        us = doc["thresholds"]["us"]
        print(f"{key:>5}  us {_num(us[key] if us else None):>3}  "
              f"top {_mm(doc['thresholds']['top'][key]):>9}  "
              f"control {_mm(doc['thresholds']['control'][key]):>9}")

    print("\ncaptaincy (armband points after the vice rule; most-captained = armband choice)")
    print(f"{'round':>5}  {'us':<20}  {'top mean':>8}  {'top most captained':<22}  "
          f"{'ctl mean':>8}  {'control most captained':<22}")
    for row in doc["captaincy"]["rounds"]:
        us = row["us"]
        ours = f"{us['captain']} {_num(us['points'])}" if us else "-"
        cells = []
        for g in GROUPS:
            most = row[g]["most_captained"]
            cells.append(f"{_num(row[g]['mean_points']):>8}  "
                         f"{(most['name'] + ' ' + format(most['share'], '.0%')) if most else '-':<22}")
        print(f"{row['round']:>5}  {ours:<20}  {cells[0]}  {cells[1]}")
    season = doc["captaincy"]["season"]
    print(f"{'total':>5}  {_num(season['us']):<20}  top {_mm(season['top'])}  "
          f"control {_mm(season['control'])}")

    print("\nchips played (managers per chip)")
    print(f"{'round':>5}  {'us':<9}  {'top':<42}  control")
    for row in doc["chips"]["rounds"]:
        print(f"{row['round']:>5}  {row['us'] or '-':<9}  {_counts(row['top']):<42}  "
              f"{_counts(row['control'])}")

    print("\ntransfers, hits, bench and auto-subs, rounds 1-" + str(n))
    hits, bench = doc["hits"], doc["bench"]
    us_hits, us_bench = hits["us"] or {}, bench["us"] or {}
    print(f"{'':<22}  {'us':>5}  {'top':>13}  {'control':>13}")
    for label, us_value, key, section in (
        ("transfers made", us_hits.get("transfers"), "transfers", hits),
        ("hit points paid", us_hits.get("cost"), "cost", hits),
        ("rounds with a hit", us_hits.get("rounds"), "rounds", hits),
        ("points on bench", us_bench.get("points_on_bench"), "points_on_bench", bench),
        ("auto-subs", us_bench.get("autosubs"), "autosubs", bench),
    ):
        print(f"{label:<22}  {_num(us_value):>5}  {_mm(section['top'][key]):>13}  "
              f"{_mm(section['control'][key]):>13}")

    spend = doc["spend"]
    if spend is None:
        print(f"\nspend: no gw{n} bootstrap in data/raw to price the round-{n} squads")
    else:
        print(f"\nsquad spend at round {n} by position (£m, gw{n} pre-deadline prices)")
        print(f"{'':<10}  {'us':>6}  {'top':>13}  {'control':>13}")
        for key in (*POSITIONS.values(), "total", "10m_plus"):
            label = "£10m+" if key == "10m_plus" else key
            us_value = spend["us"][key] if spend["us"] else None
            print(f"{label:<10}  {_num(us_value):>6}  {_mm(spend['top'][key]):>13}  "
                  f"{_mm(spend['control'][key]):>13}")
        if spend["unpriced"]:
            print(f"unpriced elements (counted as 0): {spend['unpriced']}")
    value = doc["value"]
    us_value = value["us"] or {}
    print(f"\nteam value at round {n} (API `value` and `bank`, £m)")
    for key in ("value", "bank"):
        print(f"{key:<10}  {_num(us_value.get(key)):>6}  {_mm(value['top'][key], 2):>13}  "
              f"{_mm(value['control'][key], 2):>13}")

    rec = doc["reconciliation"]
    print(f"\nrebuilt points equal history points for {rec['matched']}/{rec['checked']} "
          f"manager-rounds")
    for miss in rec["mismatches"][:5]:
        print(f"  mismatch: entry {miss['entry']} round {miss['round']}: history "
              f"{miss['history']}, rebuilt {miss['rebuilt']}")
