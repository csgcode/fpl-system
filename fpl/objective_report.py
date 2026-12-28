"""`fpl objective`: the reference scorer's report for one gameweek's squad.

Local only: the squad comes from the previous final.md's STATE block, the
two readings from players-*.json and inputs-*.json, prices from the cached
bootstrap. Every figure is printed on one labelled line so a reader (or a
grader) can quote it verbatim.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, replace
from datetime import UTC
from pathlib import Path

from fpl import objective, plan_search
from fpl.chip_window import (
    AFTER_MOVES,
    BEFORE_MOVES,
    OWNED,
    chip_window,
    chip_window_dict,
    chip_window_lines,
)
from fpl.chips import ChipTable, chip_tables, free_hit_moves
from fpl.objective import (
    CHIP_GATE,
    EQUAL_WEIGHTS,
    HIT_GATE,
    HORIZON,
    LINKED_TOP,
    NEAR_TIE,
    NEAR_TIE_MOVE,
    TRANSFER_CHIPS,
    BandLow,
    LinkedPair,
    Market,
    Move,
    PlanReport,
    Row,
    Scored,
    Unlock,
    bank_unlocks,
    best_lineup,
    boundary_pairs,
    captain_ranking,
    chosen_weights,
    dead_bench,
    evaluate_plan,
    gains_text,
    horizon_weights,
    legal_singles,
    linked_pairs,
    load_band_low,
    load_views,
    pool,
    ret5_text,
    team_value_market,
)
from fpl.persistence import RETRO_ROOT
from fpl.season_store import History
from fpl.sell_file import load_sell_file
from fpl.service import load_cached_bootstrap
from fpl.squad_base import FREE_HIT, SquadBase, fielded_squad, latest_final, squad_base
from fpl.state import ChipUse, DecisionState
from fpl.store import SnapshotStore
from fpl.transfer_bar import (
    CLUB_READINGS,
    DEFAULT_BAR,
    FREE_COMBINED_FLOOR,
    MOVE_SCOPE,
    Bar,
    TransferBar,
    load_form,
)
from fpl.week_weights import WeekWeights

DECISIONS_ROOT = Path("data/decisions")
ANALYSIS_ROOT = Path("data/analysis")
SQUAD_SIZE = 15
RELAYED = "relayed"
SELL_BASES = (RELAYED, "reconstructed")
TIE_BREAK_LABEL = "tie-break move:"
TIE_GROUP_LABEL = "tie-break group:"
LINKED_LABEL = "linked pairs"
UNLOCK_LABEL = "bank unlock"
BAR_LABEL = "transfer bar"
EVIDENCE_INDENT = " " * 6


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--analysis-root", type=Path, default=ANALYSIS_ROOT,
                        help="root holding gw{N}/players-*.json and inputs-*.json")
    parser.add_argument("--from-final", type=Path,
                        help=f"the squad's STATE block (default: the latest "
                             f"{DECISIONS_ROOT}/gw{{M}}/final.md with M < N)")
    parser.add_argument("--fielded", action="store_true",
                        help="score the 15 that --from-final fields in gameweek N itself, a "
                             "free hit 15 included; for the late pass's lineup lines")
    parser.add_argument("--sell-file", type=Path,
                        help="data/executor/gw{N}/sell-prices.json from `auth-check`: "
                             "selling prices, bank and free transfers read from my-team "
                             "(basis relayed)")
    parser.add_argument("--sell", type=_sell_list,
                        help="selling prices, ID:£m,... covering all 15 ids; needs --sell-basis")
    parser.add_argument("--sell-basis", choices=SELL_BASES,
                        help="where the --sell prices came from: relayed = each read from "
                             "my-team; reconstructed = any of them worked out by hand")
    parser.add_argument("--bank", type=float, help="bank in £m (default: the STATE bank)")
    parser.add_argument("--free-transfers", type=int,
                        help="free transfers this deadline (default: the STATE's banked count)")
    parser.add_argument("--moves", type=_move_list,
                        help="the plan as OUT:IN id pairs, comma-separated, or 'none'; "
                             "grades it (exit 1 on FAIL, unless the plan door is open for it)")
    parser.add_argument("--chip", choices=TRANSFER_CHIPS)
    parser.add_argument("--top", type=int, default=10, help="single moves listed")
    parser.add_argument("--retro-root", type=Path, default=RETRO_ROOT,
                        help="calibration ledgers gw{M}-calibration.json the points-form "
                             "conditions read")
    parser.add_argument("--format", choices=("table", "json"), default="table")


def run(data_root: Path, args: argparse.Namespace) -> int:
    gw = args.gw
    if args.fielded:
        if args.from_final is None:
            raise ValueError("--fielded needs --from-final, the final.md of gameweek N")
        base = fielded_squad(args.from_final, gw=gw)
    else:
        base = squad_base(args.from_final or latest_final(gw, DECISIONS_ROOT))
    state = base.state
    if state.picks is None:
        raise ValueError(f"{base.squad_path} has no picks: in its STATE block")
    squad = [pick.id for pick in sorted(state.picks.picks, key=lambda p: p.position)]
    history = History.from_args(data_root, args)
    blend, prior = load_views(SnapshotStore(data_root), args.analysis_root, gw, history)
    band = load_band_low(SnapshotStore(data_root), args.analysis_root, gw)
    chosen = chosen_weights(data_root, gw)
    missing = [pid for pid in squad if pid not in blend or pid not in prior]
    if missing:
        raise ValueError(f"squad ids missing from the EP views: {', '.join(map(str, missing))}")
    money = _money(args, state, squad, blend)
    market = money.market
    form = (load_form(history, gw, sorted(set(squad) | pool(blend, prior)),
                      retro_root=args.retro_root)
            if any(c.reads for c in DEFAULT_BAR.conditions) else None)
    bar = TransferBar(DEFAULT_BAR, form)
    moves = args.moves if args.moves is not None else []
    played = state.chips_used + ((ChipUse(chip=state.chip, gw=state.gw),) if state.chip else ())
    tables = chip_tables(squad, market, blend, prior, gw=gw,
                         chips=load_cached_bootstrap(SnapshotStore(data_root), gw).chips,
                         used=played)
    expiring = any(t.chip.name == args.chip and t.chip.start_event <= gw and t.verdict.play
                   for t in tables)
    report = evaluate_plan(squad, moves, market, blend, prior, chip=args.chip,
                           expiring=expiring, bar=bar, band_low=band)
    chip_squad, squad_label = _chip_squad(squad, moves, args.chip)
    window = chip_window(SnapshotStore(data_root), args.analysis_root, gw, chip_squad, blend,
                         prior, played, history)
    singles = legal_singles(squad, market, blend, prior, band_low=band)
    single_bars = {s.move: bar.of(s.move, blend, market.free_transfers)
                   for s in singles[:args.top]}
    blocked = None if args.chip else Blocked(
        linked_pairs(squad, market, blend, prior, bar=bar, band_low=band),
        bank_unlocks(squad, market, blend, prior, bar=bar, band_low=band))
    plans = None if args.chip else plan_search.read_plans(
        squad, args.moves, market, blend, prior, bar=bar, band_low=band)
    if _by_plan_rule(plans):
        report = replace(report, verdict_reasons=plans.reasons)
    if args.format == "json":
        document = _document(gw, base, squad, money, report, singles, blend, prior, args,
                             blocked, bar, single_bars, band, chosen)
        document["chips"] = [_chip_dict(table, squad, blend) for table in tables]
        document["plan_search"] = (None if plans is None
                                   else plan_search.plan_document(plans, blend))
        document["chip_window"] = chip_window_dict(window, blend, tables, squad_label)
        print(json.dumps(document, indent=1, ensure_ascii=False))
    else:
        for line in _table(gw, base, squad, money, report, singles, blend, prior, args,
                           blocked, bar, single_bars, band, plans, chosen):
            print(line)
        for line in _chip_lines(tables, squad, gw, blend):
            print(line)
        for line in chip_window_lines(window, blend, tables, squad_label):
            print(line)
    if args.moves is None:
        return 0
    if plans is not None and plans.door is not None and plans.door.admits_given:
        return 0
    return 1 if report.verdict_reasons else 0


def _by_plan_rule(plans: plan_search.PlanReading | None) -> bool:
    """Whether the plan rule, not the per-move gates, gives the verdict."""
    return plan_search.PLAN_RULE_BINDING and plans is not None and plans.reasons is not None


def _chip_squad(squad: list[int], moves: list[Move], chip: str | None) -> tuple[list[int], str]:
    """The squad the chip window scores: the one held after this gameweek."""
    if chip == "freehit":
        return squad, OWNED
    if not moves:
        return squad, BEFORE_MOVES
    after = list(squad)
    for move in moves:
        after[after.index(move.out)] = move.into
    return after, AFTER_MOVES


@dataclass(frozen=True)
class Blocked:
    """Moves the bank blocks on their own: printed, never graded."""

    pairs: list[LinkedPair]
    unlocks: list[Unlock]


def _state_note(base: SquadBase) -> str:
    if base.squad_path == base.path:
        return ""
    why = [f"gw{base.state.gw} played {base.state.chip}"] if base.state.chip == FREE_HIT else []
    if base.swapped:
        why.append("with the late swap made")
    return f" ({', '.join(why)}; chips and free transfers from {base.path})"


@dataclass(frozen=True)
class Money:
    """The market and the `sell basis:` line that says where its money came from."""

    market: Market
    basis_line: str
    sell_file: Path | None = None


def _money(args: argparse.Namespace, state: DecisionState, squad: list[int],
           blend: dict[int, Row]) -> Money:
    if args.sell_file is not None:
        return _sell_file_money(args, squad, state.free_transfers_banked)
    bank = round((args.bank if args.bank is not None else state.bank) * 10)
    free = args.free_transfers if args.free_transfers is not None else state.free_transfers_banked
    if args.sell is None:
        if args.sell_basis is not None:
            raise ValueError("--sell-basis labels a --sell list; pass both or neither")
        # The STATE team value is its selling-price sum plus its bank; a --bank
        # override replaces that bank.
        team_value = round(state.team_value * 10) - round(state.bank * 10) + bank
        market = team_value_market(squad, blend, team_value=team_value, bank=bank,
                                   free_transfers=free)
        total = sum(market.sell.values())
        return Money(market, (
            f"sell basis: {market.sell_basis} (Σ sell {_m(total)} at now_cost + bank "
            f"{_m(market.bank)} = {_m(total + market.bank)} = min(team_value {_m(team_value)}, "
            f"Σ now_cost + bank {_m(bank)} = {_m(total + bank)}))"))
    _check_covers(args.sell, squad, "--sell")
    if args.sell_basis is None:
        raise ValueError(f"--sell needs --sell-basis {'|'.join(SELL_BASES)}: relayed when "
                         f"every price was read from my-team, else reconstructed")
    market = Market(dict(args.sell), bank, free, args.sell_basis)
    return Money(market, _basis_line(market))


def _sell_file_money(args: argparse.Namespace, squad: list[int], state_free: int) -> Money:
    others = [flag for flag, value in (("--sell", args.sell), ("--sell-basis", args.sell_basis),
                                       ("--bank", args.bank)) if value is not None]
    if others:
        raise ValueError(f"--sell-file states the selling prices and bank; drop "
                         f"{', '.join(others)}")
    sell = load_sell_file(args.sell_file)
    if sell.gw != args.gw:
        raise ValueError(f"{args.sell_file} is my-team as read for gw{sell.gw}, not gw{args.gw}; "
                         f"run `fpl auth-check --gw {args.gw}`")
    _check_covers(sell.sell_prices(), squad, "--sell-file")
    free = (args.free_transfers if args.free_transfers is not None
            else sell.free_transfers if sell.free_transfers is not None else state_free)
    market = Market(sell.sell_prices(), sell.bank, free, RELAYED)
    read_at = sell.read_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M")
    return Money(market, (
        f"{_basis_line(market)}; sell file {args.sell_file} (my-team read {read_at} UTC, "
        f"free transfers {_blank(sell.free_transfers)})"), args.sell_file)


def _check_covers(sell: dict[int, int], squad: list[int], flag: str) -> None:
    if set(sell) != set(squad):
        missing = sorted(set(squad) - set(sell))
        extra = sorted(set(sell) - set(squad))
        raise ValueError(f"{flag} must cover all {SQUAD_SIZE} squad ids of the STATE "
                         f"(missing {missing}, not in the squad {extra})")


def _basis_line(market: Market) -> str:
    total = sum(market.sell.values())
    return (f"sell basis: {market.sell_basis} (Σ sell {_m(total)} + bank {_m(market.bank)} = "
            f"{_m(total + market.bank)})")


def _blank(value: object) -> str:
    return "unknown" if value is None else str(value)


def _sell_list(raw: str) -> dict[int, int]:
    prices = {}
    for item in raw.split(","):
        pid, _, price = item.strip().partition(":")
        try:
            prices[int(pid)] = round(float(price) * 10)
        except ValueError:
            raise argparse.ArgumentTypeError(f"bad --sell item {item!r}; use ID:£m") from None
    return prices


def _move_list(raw: str) -> list[Move]:
    if raw.strip().lower() == "none":
        return []
    moves = []
    for item in raw.split(","):
        out, _, into = item.strip().partition(":")
        try:
            moves.append(Move(int(out), int(into)))
        except ValueError:
            raise argparse.ArgumentTypeError(f"bad --moves item {item!r}; use OUT:IN") from None
    return moves


# ------------------------------------------------------------- rendering


def _m(tenths: int) -> str:
    return f"{tenths / 10:.1f}"


def _move_text(move: Move, view: dict[int, Row]) -> str:
    return f"{view[move.out].name} → {view[move.into].name}"


def _pair(scored: Scored, view: dict[int, Row]) -> str:
    return _move_text(scored.move, view)


def _gate_note(scored: Scored, bar: Bar | None) -> str:
    """The verdict on one move: a free move against its bar, a hit (no bar)
    against the hit gate."""
    free = bar is not None
    gate = bar.value if bar is not None else HIT_GATE
    combined = scored.blend + scored.prior
    prior_ok = (combined >= FREE_COMBINED_FLOOR - 1e-9 if free else scored.prior > 1e-9)
    if scored.blend >= gate - 1e-9 and prior_ok:
        return f"passes {'free' if free else 'hit'} gate"
    if free and not prior_ok:
        return f"fails (blend + prior {_minus(combined)} < {FREE_COMBINED_FLOOR:g})"
    if not prior_ok:
        return "fails (prior sign flip)"
    return f"fails (blend < {bar.text() if bar is not None else gate})"


def _minus(value: float) -> str:
    return f"{value:+.2f}".replace("-", "−")


def _bar_note(scored: Scored, bar: Bar | None) -> str:
    head = f"bar {bar.text()}" if bar is not None else f"hit gate {HIT_GATE}"
    return f"{head}: {_gate_note(scored, bar)}{_unread('; ', bar)}"


def _unread(separator: str, bar: Bar | None) -> str:
    """The conditions that could not be read for this move."""
    return f"{separator}n/a: {bar.unread_text()}" if bar is not None and bar.unread else ""


def _evidence_lines(bar: Bar | None):
    """The evidence of each move-specific condition that holds; deadline-wide
    ones print once under the `transfer bar:` line."""
    for held in bar.held if bar is not None else ():
        if held.scope == MOVE_SCOPE:
            yield f"{EVIDENCE_INDENT}{held.code}: {held.evidence}"


def _bar_lines(bar: TransferBar, free_transfers: int):
    line = f"{BAR_LABEL}: {bar.config.describe()}"
    if bar.config.reads(CLUB_READINGS) and not (bar.form and bar.form.clubs_read):
        line += ("; club readings: none — only the season store holds every club's "
                 "matches (--history-from store)")
    yield line
    for held in bar.deadline(free_transfers):
        yield f"  {held.code}: {held.evidence}"


def _adjusted_cells(blend: float, prior: float, drop: float) -> str:
    """Raw gains | net band-low drop | adjusted gains, from the adjusted pair."""
    return (f"{blend + drop:+.3f} | {prior + drop:+.3f} | drop {drop:.3f} | "
            f"adj {blend:+.3f} / {prior:+.3f}")


def _total_text(gain: tuple[float, float], drop: float) -> str:
    return (f"blend {gain[0] + drop:+.3f} prior {gain[1] + drop:+.3f}; drop {drop:.3f}, "
            f"adj blend {gain[0]:+.3f} prior {gain[1]:+.3f}")


def _uneven_weights(gw: int, squad: list[int], blend: dict[int, Row]) -> dict[int, float]:
    """Gameweek → week weight, empty when every gameweek left counts the same."""
    found = {gw + k: weight for k, weight in enumerate(horizon_weights(squad, blend)) if weight}
    return {} if set(found.values()) <= set(EQUAL_WEIGHTS) else found


def _weight_lines(gw: int, squad: list[int], blend: dict[int, Row], chosen: WeekWeights):
    weights = _uneven_weights(gw, squad, blend)
    if not weights:
        yield f"week weights: equal ({chosen.text()})"
        return
    shown = ", ".join(f"GW{week} {weight:.3f}" for week, weight in weights.items())
    yield (f"week weights: {shown} (sum {len(weights)}), {chosen.text()} — every gain, bar "
           f"check, drop and bench charge over the horizon is weighed; the XI, captain, bench, "
           f"free hit and chip readings of one gameweek are not")


def _table(gw, base: SquadBase, squad, money: Money, report: PlanReport, singles, blend, prior,
           args, blocked: Blocked | None, bar: TransferBar, single_bars: dict[Move, Bar],
           band: BandLow, plans: plan_search.PlanReading | None, chosen: WeekWeights):
    market = money.market
    horizon_end = gw if report.chip == "freehit" else gw + HORIZON - 1
    yield (f"objective gw{gw} — horizon GW{gw}–GW{horizon_end}; squad from {base.squad_path}"
           f"{_state_note(base)}")
    yield from _weight_lines(gw, squad, blend, chosen)
    yield money.basis_line
    yield from _bar_lines(bar, market.free_transfers)
    yield f"baseline: blend {report.baseline[0]:.3f} prior {report.baseline[1]:.3f}"
    yield (f"legal single moves: {len(singles)} (pool {len(pool(blend, prior))}); "
           f"top {args.top} by blend net of the band-low drop (raw blend | raw prior | "
           f"drop | adj blend / prior):")
    for rank, scored in enumerate(singles[:args.top], start=1):
        incoming = blend[scored.move.into]
        move_bar = single_bars[scored.move]
        yield (f"  {rank} | {_pair(scored, blend)} | "
               f"{_adjusted_cells(scored.blend, scored.prior, scored.drop)} | "
               f"bank {_m(scored.bank_after)} | "
               f"p4₃ {_p4_text(incoming)} | ret5 {ret5_text(incoming.ret5)} | "
               f"bar {move_bar.text()} | {_gate_note(scored, move_bar)}"
               f"{_unread(' | ', move_bar)}")
        yield from _evidence_lines(move_bar)
    yield _plan_line(report, market, blend)
    for index, scored in enumerate(report.marginals):
        line = f"  move {_pair(scored, blend)}: {gains_text(scored)} — "
        if report.chip:
            yield line + "chip package"
            continue
        move_bar = report.move_bars[index]
        yield line + _bar_note(scored, move_bar)
        yield from _evidence_lines(move_bar)
    yield from _after_plan_lines(report, blend)
    if report.reference:
        moves = ", ".join(f"{_pair(s, blend)} {gains_text(s)} ({_slot_text(b)})"
                          for s, b in zip(report.reference, report.reference_bars))
        yield (f"reference (greedy): {moves} — "
               f"{_total_text(report.reference_gain, report.reference_drop)}")
        for move_bar in report.reference_bars:
            yield from _evidence_lines(move_bar)
    else:
        yield "reference (greedy): bank — no move passes its gate"
    for flaw in report.unplayable_references:
        yield f"reference check skipped: {flaw}"
    yield from _tie_break_lines(report, blend, graded=args.moves is not None)
    if blocked is not None:
        yield from _blocked_lines(blocked, blend)
    if plans is not None:
        yield from plan_search.plan_lines(plans, blend)
    if args.moves is None:
        yield "verdict: none — pass --moves OUT:IN,... (or --moves none to bank) to grade a plan"
    elif report.verdict_reasons:
        yield "verdict: FAIL: " + "; ".join(report.verdict_reasons)
    else:
        yield "verdict: PASS" + _judged_text(report, blend, plans)
    yield from _lineup_lines(gw, list(report.squad_after), blend, band)


def _after_plan_lines(report: PlanReport, blend):
    nb, nb_bar = report.next_best, report.next_best_bar
    if nb is None:
        yield "after plan, best single: none legal"
        return
    if report.next_best_breaks:
        broken = ", ".join(_move_text(move, blend) for move in report.next_best_breaks)
        note = f"{_slot_text(nb_bar)}: passes alone, breaks {broken}{_unread('; ', nb_bar)}"
    else:
        note = _bar_note(nb, nb_bar)
    yield f"after plan, best single: {_pair(nb, blend)} {gains_text(nb)} — {note}"
    yield from _evidence_lines(nb_bar)


def _slot_text(bar: Bar | None) -> str:
    return f"bar {bar.text()}" if bar is not None else f"hit gate {HIT_GATE}"


def _judged_text(report: PlanReport, blend, plans: plan_search.PlanReading | None) -> str:
    if report.chip or not report.marginals:
        return ""
    if _by_plan_rule(plans):
        return " — judged as one plan by the plan rule"
    judged = "; ".join(f"{_pair(s, blend)} against {_slot_text(b)}"
                       for s, b in zip(report.marginals, report.move_bars))
    return f" — {judged}"


def _moves_text(table: ChipTable, squad, blend) -> str:
    moves = free_hit_moves(squad, table.free_hit_now, blend)
    return ",".join(f"{m.out}:{m.into}" for m in moves) or "none"


def _chip_lines(tables, squad, gw, blend):
    for table in tables:
        window = table.chip
        readings = ", ".join(f"GW{r.gw} {r.blend:+.3f} / {r.prior:+.3f}" for r in table.rows)
        yield (f"chip {window.name} GW{window.start_event}–{window.stop_event}: {readings} — "
               f"verdict: {table.verdict.text}")
        if table.free_hit_now is not None:
            squad_now = table.free_hit_now
            yield (f"  freehit squad GW{gw}: --moves {_moves_text(table, squad, blend)} "
                   f"(cost {_m(squad_now.cost)}, captain {blend[squad_now.captain].name})")


def _chip_dict(table: ChipTable, squad, blend) -> dict:
    return {
        "chip": table.chip.name, "start": table.chip.start_event, "stop": table.chip.stop_event,
        "rows": [{"gw": r.gw, "blend": round(r.blend, 3), "prior": round(r.prior, 3)}
                 for r in table.rows],
        "verdict": {"expiring": table.verdict.expiring, "play": table.verdict.play,
                    "best_gw": table.verdict.best_gw, "text": table.verdict.text},
        "free_hit_moves": (_moves_text(table, squad, blend)
                           if table.free_hit_now is not None else None),
    }


def _p4_text(row: Row) -> str:
    if row.p4_3 is None or row.position not in objective.P4_CALIBRATED:
        return "-"
    return f"{row.p4_3:.2f}"


def _tie_break_lines(report: PlanReport, blend, *, graded: bool):
    if report.chip:
        return
    if not report.tie_breaks:
        yield f"{TIE_BREAK_LABEL} none within {NEAR_TIE_MOVE}"
    for tie in report.tie_breaks:
        yield (f"{TIE_BREAK_LABEL} {_pair(tie.incumbent, blend)} {tie.incumbent.blend:+.3f} v "
               f"{_pair(tie.challenger, blend)} {tie.challenger.blend:+.3f} — winner "
               f"{_pair(tie.winner, blend)} ({tie.reason})")
    for group in report.tie_groups:
        yield (f"{TIE_GROUP_LABEL} {blend[group.winner.move.out].name} winner "
               f"{blend[group.winner.move.into].name} (decided by {group.decided_by.value})")
    if not graded:
        return
    if not report.tie_groups:
        yield "tie-break: none in band"
    taken = {scored.move for scored in report.marginals}
    for group in report.tie_groups:
        winner = _pair(group.winner, blend)
        others = [m for m in group.members if m != group.winner and m.move in taken]
        if group.winner.move in taken:
            yield f"tie-break: plan takes {winner}"
        elif others:
            yield (f"tie-break: plan takes {_pair(others[0], blend)}, not the winner "
                   f"{winner}")
        else:
            yield f"tie-break: plan takes none of the tie; winner {winner}"


def _blocked_lines(blocked: Blocked, blend):
    if not blocked.pairs:
        yield f"{LINKED_LABEL}: none — no unaffordable buy has a second sale that pays for it"
    else:
        yield (f"{LINKED_LABEL}: top {LINKED_TOP} by blend, one per two sales — the first buy "
               f"is unaffordable alone, the second sale pays for it; gains score the pair as "
               f"one plan, while the gate judges each move's marginal against its bar")
    for rank, pair in enumerate(blocked.pairs, start=1):
        bars = " / ".join(b.text() for b in pair.bars)
        yield (f"  {rank} | {_move_text(pair.upgrade, blend)} + "
               f"{_move_text(pair.funding, blend)} | "
               f"{_adjusted_cells(pair.blend, pair.prior, pair.drop)} | "
               f"bank {_m(pair.bank_after)} | bars {bars}")
        for move_bar in pair.bars:
            yield from _evidence_lines(move_bar)
    if not blocked.unlocks:
        yield f"{UNLOCK_LABEL}: none — no unaffordable single would pass its bar"
    else:
        yield (f"{UNLOCK_LABEL}: smallest extra bank that lets an unaffordable single pass "
               f"its bar (blend ≥ bar, blend + prior ≥ {FREE_COMBINED_FLOOR:g})")
    for rank, unlock in enumerate(blocked.unlocks, start=1):
        yield (f"  {rank} | +£{_m(unlock.extra)}m | {_move_text(unlock.move, blend)} | "
               f"{_adjusted_cells(unlock.blend, unlock.prior, unlock.drop)} | "
               f"bar {unlock.bar.text()}"
               f"{_unread(' | ', unlock.bar)}")
        yield from _evidence_lines(unlock.bar)


def _plan_line(report: PlanReport, market: Market, blend) -> str:
    moves = ", ".join(_pair(s, blend) for s in report.marginals) or "none"
    if report.chip:
        gate = ("expiring-chip gate: > 0 over the greedy plan" if report.expiring
                else f"chip gate: ≥ {CHIP_GATE} over the greedy plan")
        tail = (f"transfers {report.used} under {report.chip} (FT unchanged "
                f"({market.free_transfers})); {gate}")
    else:
        tail = (f"transfers {report.used} (free {market.free_transfers}, hits {report.hits}); "
                f"FT next {report.ft_next}")
    return (f"plan: {moves} — {_total_text(report.gain, report.drop)}; "
            f"bank {_m(report.bank_after)}; {tail}")


def _captains(squad: list[int], blend: dict[int, Row], band: BandLow
              ) -> tuple[list[tuple[int, float, float]], list[tuple[int, float, float]]]:
    """(undiscounted, band-low) captain rankings of the XI: GW-N EP, and GW-N
    EP less the GW-N band-low drop."""
    lineup = best_lineup(squad, blend, 0)
    return captain_ranking(lineup, blend), captain_ranking(lineup, blend, band_low=band)


def _differs(plain, banded) -> bool:
    return [pid for pid, *_ in plain] != [pid for pid, *_ in banded]


def _lineup_lines(gw: int, squad: list[int], blend: dict[int, Row], band: BandLow):
    lineup = best_lineup(squad, blend, 0)
    names = ", ".join(blend[pid].name for pid in lineup.xi)
    plain, banded = _captains(squad, blend, band)
    captains = ", ".join(f"{blend[pid].name} {ep:.3f} {p0:.2f}" for pid, ep, p0 in plain)
    formation = "-".join(map(str, lineup.formation))
    yield (f"GW{gw} XI {formation} {lineup.points:.3f}: {names}; captain top 5: {captains}")
    if _differs(plain, banded):
        shown = ", ".join(f"{blend[pid].name} {score:.3f} (drop {band.week(pid, 0):.3f}) "
                          f"{p0:.2f}" for pid, score, p0 in banded)
        yield (f"captain band-low top 5 (GW{gw} EP − band-low drop; differs, so it "
               f"replaces the ranking above): {shown}")
    pairs = boundary_pairs(squad, lineup, blend)
    shown = " ; ".join(
        f"{blend[a].name} {ea:.3f} (DefCon {blend[a].defcon_share:.3f}) | "
        f"{blend[b].name} {eb:.3f} ({blend[b].defcon_share:.3f})"
        for a, b, ea, eb, _ in pairs) or "none"
    yield f"boundary pairs within {NEAR_TIE}: {shown}"
    dead = set(dead_bench(lineup, blend))
    bench = ", ".join(
        f"{blend[pid].name} {blend[pid].ep(0):.3f}"
        + (f" (p {blend[pid].p_start0:.2f} — dead)" if pid in dead else "")
        for pid in lineup.bench)
    yield f"bench: {bench}"


def _gains_dict(blend: float, prior: float, drop: float) -> dict:
    """Raw gains as `blend`/`prior`, the net band-low `drop`, and the
    `adjusted` gains every gate judges."""
    return {"blend": round(blend + drop, 3), "prior": round(prior + drop, 3),
            "drop": round(drop, 3),
            "adjusted": {"blend": round(blend, 3), "prior": round(prior, 3)}}


def _scored_dict(scored: Scored, view) -> dict:
    return {"out": scored.move.out, "in": scored.move.into, "name": _pair(scored, view),
            **_gains_dict(scored.blend, scored.prior, scored.drop),
            "bank_after": scored.bank_after / 10}


def _bar_dict(bar: Bar | None) -> dict | None:
    """None for a hit, which faces the hit gate instead."""
    if bar is None:
        return None
    return {"value": round(bar.value, 3),
            "held": [{"code": h.code, "adjustment": h.adjustment, "evidence": h.evidence}
                     for h in bar.held],
            "unread": [{"code": code, "why": why} for code, why in bar.unread]}


def _with_bar(scored: Scored, view, bar: Bar | None) -> dict:
    return {**_scored_dict(scored, view), "bar": _bar_dict(bar)}


def _p4_value(row: Row) -> float | None:
    return None if _p4_text(row) == "-" else round(row.p4_3 or 0.0, 3)


def _move_dict(move: Move, view) -> dict:
    return {"out": move.out, "in": move.into, "name": _move_text(move, view)}


def _blocked_document(blocked: Blocked | None, blend) -> dict:
    if blocked is None:
        return {"linked_pairs": None, "bank_unlock": None}
    return {
        "linked_pairs": [{"upgrade": _move_dict(pair.upgrade, blend),
                          "funding": _move_dict(pair.funding, blend),
                          **_gains_dict(pair.blend, pair.prior, pair.drop),
                          "bank_after": pair.bank_after / 10,
                          "bars": [_bar_dict(b) for b in pair.bars]}
                         for pair in blocked.pairs],
        "bank_unlock": [{**_move_dict(unlock.move, blend), "extra": unlock.extra / 10,
                         **_gains_dict(unlock.blend, unlock.prior, unlock.drop),
                         "bar": _bar_dict(unlock.bar)}
                        for unlock in blocked.unlocks],
    }


def _document(gw, base: SquadBase, squad, money: Money, report: PlanReport, singles, blend, prior,
              args, blocked: Blocked | None, bar: TransferBar, single_bars: dict[Move, Bar],
              band: BandLow, chosen: WeekWeights):
    market = money.market
    lineup = best_lineup(list(report.squad_after), blend, 0)
    plain, banded = _captains(list(report.squad_after), blend, band)
    weights = _uneven_weights(gw, squad, blend)
    return {
        "gw": gw,
        **({"week_weights": {str(week): round(weight, 6) for week, weight in weights.items()}}
           if weights else {}),
        "week_weights_from": chosen.document(),
        "squad_from": str(base.squad_path),
        "state_from": str(base.path),
        "sell_basis": market.sell_basis,
        "sell_file": None if money.sell_file is None else str(money.sell_file),
        "budget": (sum(market.sell[pid] for pid in squad) + market.bank) / 10,
        "transfer_bar": {"base": bar.config.base, "combined_floor": FREE_COMBINED_FLOOR,
                         "description": bar.config.describe(),
                         "club_readings": bool(bar.form and bar.form.clubs_read),
                         "deadline": [{"code": h.code, "adjustment": h.adjustment,
                                       "evidence": h.evidence}
                                      for h in bar.deadline(market.free_transfers)]},
        "baseline": {"blend": round(report.baseline[0], 3),
                     "prior": round(report.baseline[1], 3)},
        "legal_singles": len(singles),
        "pool": len(pool(blend, prior)),
        "top": [{**_with_bar(s, blend, single_bars[s.move]),
                 "p4_3": _p4_value(blend[s.move.into]),
                 "ret5": list(blend[s.move.into].ret5) if blend[s.move.into].ret5 else None}
                for s in singles[:args.top]],
        "plan": {
            "moves": [_with_bar(s, blend, b) for s, b in
                      zip(report.marginals, report.move_bars or (None,) * len(report.marginals))],
            "gain": {"blend": round(report.gain[0] + report.drop, 3),
                     "prior": round(report.gain[1] + report.drop, 3)},
            "drop": round(report.drop, 3),
            "adjusted": {"blend": round(report.gain[0], 3), "prior": round(report.gain[1], 3)},
            "bank_after": report.bank_after / 10, "used": report.used, "hits": report.hits,
            "ft_next": report.ft_next, "chip": report.chip,
        },
        "next_best": ({**_with_bar(report.next_best, blend, report.next_best_bar),
                       "breaks": [_move_dict(m, blend) for m in report.next_best_breaks]}
                      if report.next_best else None),
        "reference": [_with_bar(s, blend, b)
                      for s, b in zip(report.reference, report.reference_bars)],
        "tie_breaks": [{"incumbent": _scored_dict(tie.incumbent, blend),
                        "challenger": _scored_dict(tie.challenger, blend),
                        "winner": _scored_dict(tie.winner, blend), "reason": tie.reason}
                       for tie in report.tie_breaks],
        "tie_groups": [{"best": _scored_dict(group.best, blend),
                        "winner": _scored_dict(group.winner, blend),
                        "decided_by": group.decided_by.value}
                       for group in report.tie_groups],
        "reference_gain": {"blend": round(report.reference_gain[0] + report.reference_drop, 3),
                           "prior": round(report.reference_gain[1] + report.reference_drop, 3)},
        "reference_drop": round(report.reference_drop, 3),
        "reference_adjusted": {"blend": round(report.reference_gain[0], 3),
                               "prior": round(report.reference_gain[1], 3)},
        "unplayable_references": list(report.unplayable_references),
        **_blocked_document(blocked, blend),
        "verdict": (None if args.moves is None
                    else "FAIL" if report.verdict_reasons else "PASS"),
        "verdict_reasons": list(report.verdict_reasons),
        "xi": {"formation": "-".join(map(str, lineup.formation)), "ids": list(lineup.xi),
               "points": round(lineup.points, 3), "captain": lineup.captain},
        "captain_band_low": {
            "differs": _differs(plain, banded),
            "ranking": [{"id": pid, "name": blend[pid].name, "ep": round(blend[pid].ep(0), 3),
                         "drop": round(band.week(pid, 0), 3), "score": round(score, 3),
                         "p_start0": p0} for pid, score, p0 in banded]},
        "bench": list(lineup.bench),
        "dead_bench": dead_bench(lineup, blend),
    }
