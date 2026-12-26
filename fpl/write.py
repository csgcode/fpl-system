"""Authenticated write path: my-team reads, lineup POSTs, transfer POSTs.

Retries stay pinned to GET — a retried POST could double-apply a transfer.
Responses derived from the authenticated session are never cached into the
raw snapshot dirs. This module writes one file itself: the audit record under
the executor store after an --apply, holding payloads and verification
results, never credentials. A transfer run with moves to make also calls the
injected `live_bootstrap`; the CLI's one refetches the public bootstrap and
saves it as an ordinary raw snapshot, archiving the copy the plan read.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from fpl.api import BASE_URL, Fetched
from fpl.auth import AuthCredentials
from fpl.models import Bootstrap, MyTeam, MyTeamTransfersState
from fpl.plan import (
    DEFAULT_TRANSFER_HIT,
    LINEUP_CHIPS,
    NO_HIT_CHIPS,
    TRANSFER_CHIPS,
    pair_by_position,
    validate_formation,
)
from fpl.service import load_cached_bootstrap
from fpl.state import PlannedPicks
from fpl.store import ARCHIVE_STAMP_FORMAT, SnapshotStore, utcnow

TRANSFERS_URL = f"{BASE_URL}/transfers/"
DEADLINE_MARGIN = timedelta(minutes=30)


def my_team_url(team_id: int) -> str:
    return f"{BASE_URL}/my-team/{team_id}/"


TRANSFER_ID_LENGTH = 12


def transfer_id(payload: Mapping) -> str:
    """Names one set of transfers for one gameweek, at the prices they would be
    sent at, so a user's approval can be matched to the payload that is about
    to be sent. A price that moves after the dry run changes the id, so the
    approval of the old prices cannot send the new ones."""
    rows = sorted(
        [
            row["element_out"],
            row["element_in"],
            row["selling_price"],
            row["purchase_price"],
        ]
        for row in payload["transfers"]
    )
    canonical = json.dumps(
        {
            "entry": payload["entry"],
            "event": payload["event"],
            "transfers": rows,
            "chip": payload["chip"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()[:TRANSFER_ID_LENGTH]


class SessionExpiredError(RuntimeError):
    def __init__(self, refresh_failure: str | None = None) -> None:
        recapture = (
            "re-copy credentials from browser devtools (see docs/api-write.md)"
        )
        super().__init__(
            "session expired — " + recapture
            if refresh_failure is None
            else f"session expired and refresh failed ({refresh_failure}) — "
            f"{recapture}"
        )
        self.refresh_failure = refresh_failure


class DeadlineError(ValueError):
    pass


class VerifyMismatchError(RuntimeError):
    def __init__(self, problems: Sequence[str]) -> None:
        super().__init__(
            "verify-after-write failed: " + "; ".join(problems)
        )
        self.problems = tuple(problems)


class WriteGateway(Protocol):
    def get_json(self, url: str) -> dict | list: ...

    def post_json(self, url: str, payload: dict) -> dict | list | None: ...


class AuthenticatedRequestsGateway:
    def __init__(self, credentials: AuthCredentials, timeout_s: float = 10.0) -> None:
        self._timeout_s = timeout_s
        self._session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=("GET",),
        )
        self._session.mount("https://", HTTPAdapter(max_retries=retry))
        self._session.headers["User-Agent"] = "fpl-system/1.0"
        # The unofficial API rejects state-changing requests without a site
        # referer; auth.json headers can override it.
        self._session.headers["Referer"] = "https://fantasy.premierleague.com/"
        self._session.headers.update(credentials.headers)
        self._session.cookies.update(credentials.cookies)

    def get_json(self, url: str) -> dict | list:
        response = self._session.get(url, timeout=self._timeout_s)
        _ensure_session_alive(response)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, (dict, list)):
            raise ValueError(
                f"expected a JSON object or array from {url}, "
                f"got {type(payload).__name__}"
            )
        return payload

    def post_json(self, url: str, payload: dict) -> dict | list | None:
        response = self._session.post(url, json=payload, timeout=self._timeout_s)
        _ensure_session_alive(response)
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()

    def close(self) -> None:
        self._session.close()

    def __enter__(self) -> AuthenticatedRequestsGateway:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


class RefreshingGateway:
    """Revives a rejected session once, then replays the request.

    Reactive, never proactive: the bearer is refreshed only when the server
    actually refuses it. A working token is left alone, which matters because
    each refresh rotates the refresh token — spending one per request would
    turn a months-long credential into a moving target for no gain.

    Exactly one replay. A 401/403 is refused before it changes anything, so
    replaying even a transfer POST cannot double-apply it; but a second
    rejection means the refresh did not help, and looping on it would hammer
    the identity provider while the deadline runs down.
    """

    def __init__(
        self,
        credentials: AuthCredentials,
        build_gateway: Callable[[AuthCredentials], WriteGateway],
        refresh: Callable[[AuthCredentials], AuthCredentials],
        on_refreshed: Callable[[AuthCredentials], None] | None = None,
    ) -> None:
        self._credentials = credentials
        self._build = build_gateway
        self._refresh = refresh
        self._on_refreshed = on_refreshed
        self._inner = build_gateway(credentials)
        # Set once a refresh has been tried and the session is still refused:
        # further attempts cannot help.
        self._spent = False

    def get_json(self, url: str) -> dict | list:
        return self._attempt(lambda gateway: gateway.get_json(url))

    def post_json(self, url: str, payload: dict) -> dict | list | None:
        return self._attempt(lambda gateway: gateway.post_json(url, payload))

    def close(self) -> None:
        closer = getattr(self._inner, "close", None)
        if callable(closer):
            closer()

    def __enter__(self) -> RefreshingGateway:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def _attempt(self, operation: Callable[[WriteGateway], object]) -> object:
        try:
            return operation(self._inner)
        except SessionExpiredError:
            if self._spent:
                raise
            self._renew()
        try:
            return operation(self._inner)
        except SessionExpiredError:
            self._spent = True
            raise

    def _renew(self) -> None:
        try:
            refreshed = self._refresh(self._credentials)
        except Exception as exc:
            # The refresh token is dead or the provider moved: the operator
            # has to re-capture, so say that rather than surfacing an OAuth
            # error from a layer they did not call.
            self._spent = True
            raise SessionExpiredError(str(exc)) from exc
        if self._on_refreshed is not None:
            # Rotation is single-use — persist before the replay, or a crash
            # mid-request strands the session on a token already spent.
            self._on_refreshed(refreshed)
        self.close()
        self._credentials = refreshed
        self._inner = self._build(refreshed)


def _ensure_session_alive(response) -> None:
    if response.status_code in (401, 403):
        raise SessionExpiredError()


class WriteApi:
    def __init__(self, gateway: WriteGateway) -> None:
        self._gateway = gateway

    def my_team(self, team_id: int) -> Fetched:
        url = my_team_url(team_id)
        return Fetched(url=url, payload=self._gateway.get_json(url))

    def post_lineup(self, team_id: int, payload: dict) -> None:
        self._gateway.post_json(my_team_url(team_id), payload)

    def post_transfers(self, payload: dict) -> None:
        self._gateway.post_json(TRANSFERS_URL, payload)


@dataclass(frozen=True)
class LineupPlan:
    team_id: int
    url: str
    payload: dict
    already_applied: bool
    expected: PlannedPicks
    chip: str | None
    changes: tuple[str, ...] = ()


@dataclass(frozen=True)
class TransferPlan:
    team_id: int
    url: str
    payload: dict
    already_applied: bool
    outs: tuple[int, ...]
    ins: tuple[int, ...]
    notes: tuple[str, ...]
    chip: str | None = None


class WriteService:
    """`live_bootstrap` fetches the public bootstrap for a gameweek at send
    time. Incoming players are priced from it, never from the saved snapshot
    the plan was built on: prices move overnight, and a failed fetch must
    refuse rather than price from stale data."""

    def __init__(
        self,
        api: WriteApi,
        store: SnapshotStore,
        executor_store: SnapshotStore,
        *,
        live_bootstrap: Callable[[int], Bootstrap],
        now: Callable[[], datetime] = utcnow,
    ) -> None:
        self._api = api
        self._store = store
        self._executor_store = executor_store
        self._live_bootstrap = live_bootstrap
        self._now = now

    def my_team(self, team_id: int) -> MyTeam:
        return MyTeam.model_validate(self._api.my_team(team_id).payload)

    def ensure_deadline_open(
        self, gw: int, *, override_margin: bool = False
    ) -> datetime:
        bootstrap = load_cached_bootstrap(self._store, gw)
        deadline = bootstrap.deadline_for(gw)
        if deadline is None:
            raise DeadlineError(
                f"gw{gw} has no deadline in the cached bootstrap — refetch it"
            )
        now = self._now()
        if now >= deadline:
            raise DeadlineError(
                f"gw{gw} deadline ({deadline.isoformat()}) has passed — "
                "refusing to write; this cannot be forced"
            )
        if not override_margin and deadline - now < DEADLINE_MARGIN:
            margin_minutes = int(DEADLINE_MARGIN.total_seconds() // 60)
            raise DeadlineError(
                f"gw{gw} deadline ({deadline.isoformat()}) is under "
                f"{margin_minutes} minutes away — pass --force-deadline to "
                "write anyway"
            )
        return deadline

    def validate_formation(self, gw: int, picks: PlannedPicks) -> None:
        validate_formation(load_cached_bootstrap(self._store, gw), picks)

    def plan_lineup(
        self, *, team_id: int, picks: PlannedPicks, chip: str | None = None,
        refuse_active_chip: bool = False,
    ) -> LineupPlan:
        current = self.my_team(team_id)
        _ensure_squad_owns(current, picks)
        payload = {
            "picks": [
                {
                    "element": p.id,
                    "position": p.position,
                    "is_captain": p.captain,
                    "is_vice_captain": p.vice,
                }
                for p in picks.in_position_order()
            ],
            "chip": chip,
        }
        changes = _lineup_mismatches(current, picks, chip)
        if changes and refuse_active_chip:
            _ensure_no_active_chip(current, chip, LINEUP_CHIPS, "lineup",
                                   _website_lineup(current, picks))
        return LineupPlan(
            team_id=team_id,
            url=my_team_url(team_id),
            payload=payload,
            already_applied=not changes,
            expected=picks,
            chip=chip,
            changes=tuple(changes),
        )

    def apply_lineup(self, gw: int, plan: LineupPlan) -> Path:
        self._api.post_lineup(plan.team_id, plan.payload)
        after = self.my_team(plan.team_id)
        problems = _lineup_mismatches(after, plan.expected, plan.chip)
        return self._record_and_verify("set-lineup", gw, plan.team_id, plan, problems, after)

    def plan_transfers(
        self,
        *,
        gw: int,
        team_id: int,
        chip: str | None = None,
        out_ids: Sequence[int] | None = None,
        in_ids: Sequence[int] | None = None,
        target_ids: Iterable[int] | None = None,
        planned_prices: Mapping[int, int] | None = None,
        refuse_active_chip: bool = False,
    ) -> TransferPlan:
        current = self.my_team(team_id)
        squad = current.squad_ids()
        if target_ids is not None:
            target = frozenset(target_ids)
            outs = sorted(squad - target)
            ins = sorted(target - squad)
        else:
            outs, ins = _pending_transfers(list(out_ids or ()), list(in_ids or ()), squad)
        if not outs and not ins:
            _ensure_chip_not_stranded(current, chip)
            payload = {"entry": team_id, "event": gw, "transfers": [], "chip": chip}
            return TransferPlan(
                team_id=team_id, url=TRANSFERS_URL, payload=payload,
                already_applied=True, outs=(), ins=(), notes=(), chip=chip,
            )
        if refuse_active_chip:
            _ensure_no_active_chip(current, chip, TRANSFER_CHIPS, "transfers",
                                   self._website_transfers(gw, outs, ins))
        rows = self._transfer_rows(gw, current, outs, ins)
        notes = list(_price_notes(rows, planned_prices))
        if planned_prices is not None:
            _ensure_bank_covers(rows, current.transfers, planned_prices)
        notes += _hit_notes(len(rows), current.transfers, chip)
        payload = {"entry": team_id, "event": gw, "transfers": rows, "chip": chip}
        return TransferPlan(
            team_id=team_id,
            url=TRANSFERS_URL,
            payload=payload,
            already_applied=False,
            outs=tuple(sorted(outs)),
            ins=tuple(sorted(ins)),
            notes=tuple(notes),
            chip=chip,
        )

    def apply_transfers(self, gw: int, plan: TransferPlan) -> Path:
        self._api.post_transfers(plan.payload)
        after = self.my_team(plan.team_id)
        squad = after.squad_ids()
        problems = [
            f"element {out} still in squad after transfer"
            for out in plan.outs
            if out in squad
        ] + [
            f"element {incoming} missing from squad after transfer"
            for incoming in plan.ins
            if incoming not in squad
        ]
        if plan.chip is not None and not _chip_active(after, plan.chip):
            problems.append(f"chip {plan.chip} is not active")
        return self._record_and_verify(
            "make-transfers", gw, plan.team_id, plan, problems, after
        )

    def _website_transfers(self, gw: int, outs: Sequence[int], ins: Sequence[int]) -> str:
        """Read from the saved bootstrap: a refusal must not fetch a new one."""
        by_id = load_cached_bootstrap(self._store, gw).player_by_id()

        def names(ids: Sequence[int]) -> str:
            return ", ".join(f"{by_id[pid].web_name if pid in by_id else '?'} ({pid})"
                             for pid in ids)

        return f"out: {names(outs)}; in: {names(ins)}"

    def _transfer_rows(
        self, gw: int, current: MyTeam, outs: Sequence[int], ins: Sequence[int]
    ) -> list[dict]:
        by_id = self._live_bootstrap(gw).player_by_id()
        unknown = sorted(pid for pid in [*outs, *ins] if pid not in by_id)
        if unknown:
            raise ValueError(f"transfers reference unknown player ids: {unknown}")
        # Selling prices come from the authenticated read, never the bootstrap
        # and never a plan file: they encode each player's own profit rule.
        selling = {p.element: p.selling_price for p in current.picks}
        return [
            {
                "element_in": incoming,
                "element_out": out,
                "purchase_price": by_id[incoming].now_cost,
                "selling_price": selling[out],
            }
            for out, incoming in pair_by_position(list(outs), list(ins), by_id)
        ]

    def _record_and_verify(
        self,
        command: str,
        gw: int,
        team_id: int,
        plan: LineupPlan | TransferPlan,
        problems: Sequence[str],
        after: MyTeam,
    ) -> Path:
        record = {
            "command": command,
            "team_id": team_id,
            "payload": plan.payload,
            "verified": not problems,
            "problems": list(problems),
        }
        if plan.chip is not None or any(c.status_for_entry == "active" for c in after.chips):
            record["chips_after"] = [[c.name, c.status_for_entry] for c in after.chips]
            record["transfers_after"] = after.transfers.model_dump(exclude={"bank", "value"})
        stamp = self._now().strftime(ARCHIVE_STAMP_FORMAT)
        path = self._executor_store.save(
            gw, f"{command}-{stamp}", record, source_url=plan.url
        )
        if problems:
            raise VerifyMismatchError(problems)
        return path


def _lineup_mismatches(
    current: MyTeam, expected: PlannedPicks, chip: str | None
) -> list[str]:
    problems = []
    by_position = {p.position: p for p in current.picks}
    for planned in expected.in_position_order():
        actual = by_position.get(planned.position)
        if actual is None or actual.element != planned.id:
            found = actual.element if actual else "nothing"
            problems.append(
                f"position {planned.position}: expected element {planned.id}, "
                f"found {found}"
            )
            continue
        if actual.is_captain != planned.captain:
            problems.append(
                f"element {planned.id}: captain flag is {actual.is_captain}, "
                f"expected {planned.captain}"
            )
        if actual.is_vice_captain != planned.vice:
            problems.append(
                f"element {planned.id}: vice flag is {actual.is_vice_captain}, "
                f"expected {planned.vice}"
            )
    if chip is not None and not _chip_active(current, chip):
        problems.append(f"chip {chip} is not active")
    return problems


def _chip_active(current: MyTeam, chip: str) -> bool:
    return any(
        c.name == chip and c.status_for_entry == "active" for c in current.chips
    )


def _ensure_no_active_chip(
    current: MyTeam, planned: str | None, owned_by_endpoint: frozenset[str],
    endpoint: str, todo: str,
) -> None:
    """How FPL answers a second POST while a chip of that endpoint is active is
    not known, so the change is handed to the owner instead of sent."""
    active = sorted(c.name for c in current.chips
                    if c.name in owned_by_endpoint and c.status_for_entry == "active")
    unsaid = any(c.name == planned and c.status_for_entry is None for c in current.chips)
    if not active and not unsaid:
        return
    chip = ", ".join(active) or planned
    why = (f"{chip} is already active" if active
           else f"my-team does not say whether {chip} is already active")
    raise ValueError(
        f"{why}, and how FPL answers a second {endpoint} POST then is not known: it "
        "could cancel the chip or cost points. Nothing was sent. Change this on the "
        f"website — {todo} — and check there that {chip} still shows as active"
    )


def _website_lineup(current: MyTeam, picks: PlannedPicks) -> str:
    """The captain, vice and slots to change by hand; 12–15 are the bench."""
    names = {p.id: f"{p.name} ({p.id})" for p in picks.picks}
    now = {p.position: p for p in current.picks}
    captain = next((p.element for p in current.picks if p.is_captain), None)
    vice = next((p.element for p in current.picks if p.is_vice_captain), None)
    todo = [f"{role}: {names[want.id]}, now {names.get(have, 'nobody')}"
            for role, want, have in (("captain", picks.captain(), captain),
                                     ("vice", picks.vice(), vice)) if want.id != have]
    for p in picks.in_position_order():
        have = now[p.position].element if p.position in now else None
        if have != p.id:
            todo.append(f"{'slot' if p.starts else 'bench slot'} {p.position}: "
                        f"{names[p.id]}, now {names.get(have, 'nobody')}")
    return "; ".join(todo) or "no captain, bench or slot change; the chip only"


def _ensure_squad_owns(current: MyTeam, picks: PlannedPicks) -> None:
    """A lineup may only name players the entry owns. While a plan's transfers
    are unapplied its incoming players are still unowned, and the server
    rejects the whole payload — refuse first, naming the reason."""
    squad = current.squad_ids()
    missing = [p for p in picks.in_position_order() if p.id not in squad]
    if not missing:
        return
    described = ", ".join(f"{p.name} ({p.id})" for p in missing)
    raise ValueError(
        f"lineup names {len(missing)} player(s) not in the squad: {described}. "
        "Apply the plan's transfers first, then set the lineup"
    )


def _ensure_chip_not_stranded(current: MyTeam, chip: str | None) -> None:
    """Wildcard and free hit are activated by the transfers POST. With no
    transfers left to make there is no POST, so the chip would be dropped in
    silence — unless it is already active, which is what a re-run looks like."""
    if chip not in TRANSFER_CHIPS or _chip_active(current, chip):
        return
    raise ValueError(
        f"the plan plays {chip}, but no transfers remain to be made and {chip} "
        "is not active on the entry. The transfers POST is what activates it, "
        "so it would be silently skipped — play it on the site, or re-plan"
    )


def _pending_transfers(
    outs: list[int], ins: list[int], squad: frozenset[int]
) -> tuple[list[int], list[int]]:
    if len(set(outs)) != len(outs) or len(set(ins)) != len(ins):
        raise ValueError("duplicate ids in transfer request")
    if len(outs) != len(ins):
        raise ValueError(
            "each transfer swaps one player out for one in — "
            f"got {len(outs)} out, {len(ins)} in"
        )
    applied_ins = [incoming for incoming in ins if incoming in squad]
    gone_outs = [out for out in outs if out not in squad]
    if applied_ins or gone_outs:
        if len(applied_ins) == len(ins) and len(gone_outs) == len(outs):
            return [], []
        raise ValueError(
            "transfers look partially applied — already in squad: "
            f"{applied_ins}, already gone: {gone_outs}; resolve manually"
        )
    return outs, ins


def _price_notes(
    rows: Sequence[dict], planned_prices: Mapping[int, int] | None
) -> list[str]:
    if not planned_prices:
        return []
    return [
        f"price drift: element {row['element_in']} planned at "
        f"£{planned_prices[row['element_in']] / 10:.1f}m, now "
        f"£{row['purchase_price'] / 10:.1f}m"
        for row in rows
        if row["element_in"] in planned_prices
        and planned_prices[row["element_in"]] != row["purchase_price"]
    ]


def _ensure_bank_covers(
    rows: Sequence[dict],
    transfers: MyTeamTransfersState,
    planned_prices: Mapping[int, int],
) -> None:
    """Guards the plan path only. Prices move daily, so a plan that balanced
    when written can be unaffordable by the deadline; the FPL server would
    reject it opaquely."""
    if transfers.bank is None:
        return
    proceeds = sum(row["selling_price"] for row in rows)
    live_spend = sum(row["purchase_price"] for row in rows)
    remaining = transfers.bank + proceeds - live_spend
    if remaining >= 0:
        return
    planned_spend = sum(
        planned_prices.get(row["element_in"], row["purchase_price"]) for row in rows
    )
    raise ValueError(
        f"transfers need £{(live_spend - proceeds) / 10:.1f}m but the bank holds "
        f"£{transfers.bank / 10:.1f}m — short by £{-remaining / 10:.1f}m. "
        f"Live prices total £{live_spend / 10:.1f}m against £"
        f"{planned_spend / 10:.1f}m at plan time; re-plan against a fresh "
        "bootstrap rather than posting this"
    )


def _hit_notes(
    count: int, transfers: MyTeamTransfersState, chip: str | None
) -> list[str]:
    if chip in NO_HIT_CHIPS:
        return [f"chip {chip} → no hit"]
    if transfers.limit is None:
        return [f"{count} transfer(s); free-transfer limit unknown — server decides the hit"]
    made = transfers.made or 0
    cost = transfers.cost or DEFAULT_TRANSFER_HIT
    hit = max(0, count + made - transfers.limit) * cost
    return [
        f"{count} transfer(s); {made} made this GW, {transfers.limit} free → "
        f"estimated hit -{hit} pts"
    ]
