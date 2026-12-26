"""`fpl late-swap`: in a wildcard or free hit week, the free one-for-one
replacement of a decided starter ruled out after the weekly decision.

Local only, and a proposal only: it reads the week's final.md, the late
predictions, the sell file and the late prep's bootstrap, prints the options,
and writes the squad with the swap to data/late/swap/gw{N}/final.md. Sending
it stays with `make-transfers` and the owner's approval; the weekly record is
never touched.

The gain is the objective's: gameweek N alone for a free hit squad, which
lasts one week, and the weighed horizon for a wildcard squad, which stays.
Not swapping already counts the best bench player in the ruled-out player's
place. Money is integer tenths.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from fpl.models import Bootstrap, PlayerStatus
from fpl.objective import (
    CLUB_LIMIT,
    NEAR_TIE_MOVE,
    TRANSFER_CHIPS,
    BandLow,
    Move,
    Scored,
    View,
    best_lineup,
    captain_ranking,
    load_band_low,
    load_views,
    objective,
    pool,
)
from fpl.plan import pair_by_position
from fpl.season_store import History
from fpl.sell_file import SellFile, load_sell_file
from fpl.service import load_cached_bootstrap
from fpl.squad_base import FREE_HIT, LATE_SWAP_ROOT, squad_base
from fpl.state import XI_SIZE, DecisionState, PlannedPick, PlannedPicks, parse_state
from fpl.store import SnapshotStore, utcnow

DECISIONS_ROOT = Path("data/decisions")
LATE_ROOT = Path("data/late")
EXECUTOR_ROOT = Path("data/executor")
# The transfer is free, so the bar that prices a free transfer does not apply;
# two moves closer than this are already called a tie.
SWAP_BAR = NEAR_TIE_MOVE
LISTED = 3
MAX_READ_AGE = timedelta(hours=6)
# The late captaincy rule (agents/late-check.md): within CAPTAIN_NEAR points
# the surer starter leads.
CAPTAIN_NEAR = 0.5
CAPTAIN_SURE = 0.85
_YAML_BLOCK = re.compile(r"(```yaml\n)(.*?)(```)", re.DOTALL)
_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):")


@dataclass(frozen=True)
class Wallet:
    """`sells` and `bank` are my-team's, `prices` today's buying prices. The
    same sum holds whether or not the chip's transfers have been sent."""

    sells: Mapping[int, int]
    bank: int
    prices: Mapping[int, int]

    def bank_after(self, target: Iterable[int]) -> int:
        wanted = set(target)
        return (self.bank
                + sum(price for pid, price in self.sells.items() if pid not in wanted)
                - sum(self.prices[pid] for pid in wanted if pid not in self.sells))


@dataclass(frozen=True)
class Market:
    wallet: Wallet
    buyable: frozenset[int]


@dataclass(frozen=True)
class Reading:
    blend: View
    prior: View
    band: BandLow
    one_week: bool

    def score(self, squad: Sequence[int]) -> tuple[float, float]:
        if self.one_week:
            return (best_lineup(squad, self.blend, 0).points,
                    best_lineup(squad, self.prior, 0).points)
        return objective(squad, self.blend), objective(squad, self.prior)

    def drop(self, move: Move) -> float:
        return self.band.week_net([move], 0) if self.one_week else self.band.net([move])


def passes(option: Scored) -> bool:
    return option.blend >= SWAP_BAR - 1e-9 and option.prior > 1e-9


def options(squad: Sequence[int], out: int, market: Market, reading: Reading) -> list[Scored]:
    """Every affordable, club-legal replacement of `out`, best blend gain first."""
    blend = reading.blend
    base = reading.score(squad)
    clubs = Counter(blend[pid].club for pid in squad if pid != out)
    found = []
    for into in market.buyable:
        if into in squad or blend[into].position != blend[out].position \
                or clubs[blend[into].club] >= CLUB_LIMIT:
            continue
        after = [into if pid == out else pid for pid in squad]
        bank = market.wallet.bank_after(after)
        if bank < 0:
            continue
        move = Move(out, into)
        drop = reading.drop(move)
        score = reading.score(after)
        found.append(Scored(move, score[0] - base[0] - drop, score[1] - base[1] - drop,
                            bank, drop))
    return sorted(found, key=lambda s: (-round(s.blend, 9), s.move.into))


@dataclass(frozen=True)
class Proposal:
    listed: tuple[tuple[int, tuple[Scored, ...]], ...]
    taken: tuple[Scored, ...]
    squad: tuple[int, ...]


def propose(squad: Sequence[int], outs: Sequence[int], market: Market,
            reading: Reading) -> Proposal:
    """One replacement per ruled-out player, the largest gain first; each is
    scored and priced on the squad the earlier ones leave."""
    listed = tuple((out, tuple(options(squad, out, market, reading)[:LISTED])) for out in outs)
    current, left, taken = list(squad), list(outs), []
    while left:
        best = [found[0] for out in left
                if (found := [o for o in options(current, out, market, reading) if passes(o)])]
        if not best:
            break
        chosen = max(best, key=lambda s: (round(s.blend, 9), -s.move.into))
        taken.append(chosen)
        left.remove(chosen.move.out)
        current = [chosen.move.into if pid == chosen.move.out else pid for pid in current]
    return Proposal(listed, tuple(taken), tuple(current))


def swapped_picks(late: PlannedPicks, decided_captain: int, moves: Sequence[Move],
                  reading: Reading, names: Mapping[int, str]) -> PlannedPicks:
    """The 15 after `moves`, in the best XI of gameweek N. Armbands stay on
    the late lineup's players while they start, except that the captaincy is
    ranked afresh when the decided captain is the player swapped out."""
    into = {move.out: move.into for move in moves}
    slot = {into.get(p.id, p.id): p.position for p in late.picks}
    lineup = best_lineup(sorted(slot), reading.blend, 0)
    ranked = _captains(captain_ranking(lineup, reading.blend, n=XI_SIZE, band_low=reading.band))
    captain = late.captain().id
    if decided_captain in into or captain not in lineup.xi:
        captain = ranked[0]
    vice = late.vice().id
    if vice not in lineup.xi or vice == captain:
        vice = next(pid for pid in ranked if pid != captain)
    starters = sorted(lineup.xi, key=lambda pid: (reading.blend[pid].position, slot[pid]))
    return PlannedPicks(picks=tuple(
        PlannedPick(id=pid, name=names[pid], position=n, captain=pid == captain,
                    vice=pid == vice)
        for n, pid in enumerate([*starters, *lineup.bench], start=1)))


def _captains(ranked: Sequence[tuple[int, float, float]]) -> list[int]:
    top = ranked[0][1]
    sure = next((pid for pid, score, p_start in ranked
                 if top - score <= CAPTAIN_NEAR and p_start >= CAPTAIN_SURE), ranked[0][0])
    return [sure, *(pid for pid, *_ in ranked if pid != sure)]


def swapped_final(text: str, gw: int, *, picks: PlannedPicks, bank: int, team_value: int,
                  transfers: Sequence[tuple[str, str]]) -> str:
    """The week's final.md with the swap in its STATE block. Only `picks`,
    `bank`, `team_value` and `transfers_made` change; the result is parsed
    again and refused when anything else moved."""
    blocks = list(_YAML_BLOCK.finditer(text))
    if not blocks:
        raise ValueError("no STATE block in the final.md to swap in")
    made = ["transfers_made:" if transfers else "transfers_made: []",
            *(f"  - {{out: {out}, in: {into}, cost: 0}}" for out, into in transfers)]
    new = {
        "bank": [f"bank: {bank / 10:.1f}"],
        "team_value": [f"team_value: {team_value / 10:.1f}"],
        "transfers_made": made,
        "picks": ["picks:", *(
            f"  - {{id: {p.id}, name: {p.name}, position: {p.position}, "
            f"captain: {str(p.captain).lower()}, vice: {str(p.vice).lower()}}}"
            for p in picks.in_position_order())],
    }
    lines, key = [], None
    for line in blocks[-1].group(2).splitlines():
        if match := _KEY.match(line):
            key = match.group(1)
            lines += new.get(key, [line])
        elif key not in new:
            lines.append(line)
    title, _, rest = text[:blocks[-1].start(2)].partition("\n")
    note = (f"\n## LATE SWAP — the squad if the swap is made; the decision record is "
            f"data/decisions/gw{gw}/final.md\n")
    result = f"{title}\n{note}{rest}" + "\n".join(lines) + "\n" + text[blocks[-1].end(2):]
    _check_state(parse_state(text, expected_gw=gw), parse_state(result, expected_gw=gw), picks)
    return result


def _check_state(before: DecisionState, after: DecisionState, picks: PlannedPicks) -> None:
    moved = {"picks", "bank", "team_value", "transfers_made"}
    if after.picks != picks or before.model_dump(exclude=moved) != after.model_dump(exclude=moved):
        raise ValueError("the swapped STATE block does not read back as written")


# ------------------------------------------------------------------ the CLI


def run(data_root: Path, args: argparse.Namespace) -> int:
    gw = args.gw
    target = LATE_SWAP_ROOT / f"gw{gw}" / "final.md"
    if target.exists():
        raise ValueError(f"{target} exists: one late swap per gameweek")
    final = DECISIONS_ROOT / f"gw{gw}" / "final.md"
    text = _read(final)
    state = parse_state(text, expected_gw=gw)
    if state.chip not in TRANSFER_CHIPS:
        raise ValueError(f"gw{gw} plays {state.chip or 'no chip'}: a swap is free only in a "
                         f"{' or '.join(TRANSFER_CHIPS)} week")
    decided = _picks(state, final)
    late_final = LATE_ROOT / "decisions" / f"gw{gw}" / "final.md"
    late = decided
    if late_final.is_file():
        late = _picks(parse_state(_read(late_final), expected_gw=gw), late_final)
        if late.ids() != decided.ids():
            raise ValueError(f"{late_final} names another 15 than {final}")
    prev = DECISIONS_ROOT / f"gw{gw - 1}" / "final.md"
    if not prev.is_file():
        raise ValueError(f"no final.md at {prev}")
    before = _picks(squad_base(prev, expected_gw=gw - 1).state, prev).ids()

    now = utcnow()
    sell = load_sell_file(EXECUTOR_ROOT / f"gw{gw}" / "sell-prices.json")
    if sell.gw != gw:
        raise ValueError(f"the sell file is for gw{sell.gw}, not gw{gw}")
    _ensure_recent("the sell file", sell.read_at, now, "auth-check")
    fresh_store = SnapshotStore(LATE_ROOT / "raw")
    fresh = load_cached_bootstrap(fresh_store, gw)
    _ensure_recent("the late bootstrap", fresh_store.fetched_at(gw, "bootstrap"), now, "flags")
    owned = _owned_line(frozenset(sell.sell_prices()), decided.ids(), before)

    store, analysis = SnapshotStore(data_root), LATE_ROOT / "analysis"
    blend, prior = load_views(store, analysis, gw, History.from_args(data_root, args))
    missing = sorted(pid for pid in decided.ids() if pid not in blend or pid not in prior)
    if missing:
        raise ValueError(f"squad ids missing from the late predictions: {missing}")
    reading = Reading(blend, prior, load_band_low(store, analysis, gw),
                      one_week=state.chip == FREE_HIT)
    market = Market(_wallet(sell, fresh), _buyable(fresh) & pool(blend, prior) - decided.ids())
    squad = [p.id for p in decided.in_position_order()]
    outs = [p.id for p in decided.in_position_order() if p.starts and blend[p.id].p_start0 <= 0]

    scored = f"GW{gw} only" if reading.one_week else "the weighed horizon"
    print(f"late-swap gw{gw} — {state.chip}; {owned}; gain over {scored}")
    print(f"money: my-team read {_utc(sell.read_at)}, bank {_m(sell.bank)}, "
          f"budget {_m(sell.budget)}")
    if not outs:
        print("proposed: none — no decided starter has a late start chance of 0")
        return 0
    found = propose(squad, outs, market, reading)
    for line in _option_lines(found, blend, market):
        print(line)
    if not found.taken:
        print(f"proposed: none — no replacement gains {SWAP_BAR:g} on blend and more than 0 on "
              f"prior-only")
        return 0
    moves = [scored.move for scored in found.taken]
    saved = load_cached_bootstrap(store, gw).player_by_id()
    names = {pid: saved[pid].web_name for pid in saved}
    picks = swapped_picks(late, decided.captain().id, moves, reading, names)
    pairs = pair_by_position(sorted(before - picks.ids()), sorted(picks.ids() - before), saved)
    document = swapped_final(
        text, gw, picks=picks, bank=market.wallet.bank_after(picks.ids()),
        team_value=sell.budget, transfers=[(names[out], names[into]) for out, into in pairs])
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(document, encoding="utf-8")
    for scored in found.taken:
        print("swap: " + _swap_text(scored, blend, market))
        print(f"note: no team news was read for {blend[scored.move.into].name}; FPL's flag was "
              f"clear at the late prep")
    ordered = picks.in_position_order()
    print(f"lineup: {', '.join(p.name for p in ordered if p.starts)}; captain "
          f"{picks.captain().name}, vice {picks.vice().name}; bench "
          f"{', '.join(p.name for p in picks.bench())}")
    print(f"proposed: --moves {','.join(f'{m.out}:{m.into}' for m in moves)} — wrote {target}")
    return 0


def _read(path: Path) -> str:
    if not path.is_file():
        raise ValueError(f"no final.md at {path}")
    return path.read_text(encoding="utf-8")


def _picks(state: DecisionState, path: Path) -> PlannedPicks:
    if state.picks is None:
        raise ValueError(f"{path} has no picks: in its STATE block")
    return state.picks


def _ensure_recent(what: str, read_at: datetime | None, now: datetime, command: str) -> None:
    if read_at is None:
        raise ValueError(f"{what} has no recorded read time. Re-run `{command}`")
    if now - read_at > MAX_READ_AGE:
        hours = (now - read_at).total_seconds() / 3600
        limit = MAX_READ_AGE.total_seconds() / 3600
        raise ValueError(f"{what} is {hours:.1f}h old, over {limit:g}h: "
                         f"its prices may have moved. Re-run `{command}`")


def _owned_line(owned: frozenset[int], decided: frozenset[int], before: frozenset[int]) -> str:
    if owned == decided:
        return "the chip's transfers are applied"
    if owned == before:
        return "the chip's transfers are not applied yet, so the swap goes out with them"
    raise ValueError(f"my-team holds neither the decided 15 (missing {sorted(decided - owned)}) "
                     f"nor the squad before the chip (missing {sorted(before - owned)})")


def _wallet(sell: SellFile, fresh: Bootstrap) -> Wallet:
    return Wallet(sell.sell_prices(), sell.bank, {p.id: p.now_cost for p in fresh.elements})


def _buyable(fresh: Bootstrap) -> frozenset[int]:
    return frozenset(p.id for p in fresh.elements if p.status is PlayerStatus.AVAILABLE
                     and p.chance_of_playing_next_round in (None, 100))


def _option_lines(found: Proposal, blend: View, market: Market) -> Iterable[str]:
    for out, listed in found.listed:
        if not listed:
            yield f"option: {blend[out].name} ({out}) → none affordable and legal"
        for scored in listed:
            verdict = "passes" if passes(scored) else "fails"
            yield (f"option: {_swap_text(scored, blend, market)} — {verdict} (blend ≥ "
                   f"{SWAP_BAR:g}, prior > 0)")


def _swap_text(scored: Scored, blend: View, market: Market) -> str:
    out, into = blend[scored.move.out], blend[scored.move.into]
    sold = market.wallet.sells.get(out.id)
    sale = "not bought yet" if sold is None else f"sell £{_m(sold)}m"
    buy = ("already owned" if into.id in market.wallet.sells
           else f"buy £{_m(market.wallet.prices[into.id])}m")
    return (f"{out.name} ({out.id}) → {into.name} ({into.id}), {sale}, {buy}, start "
            f"{into.p_start0:.2f}, blend {scored.blend:+.3f} prior {scored.prior:+.3f}, "
            f"bank {_m(scored.bank_after)}")


def _m(tenths: int) -> str:
    return f"{tenths / 10:.1f}"


def _utc(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")
