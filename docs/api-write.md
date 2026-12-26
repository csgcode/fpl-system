# Authenticated write path — setup & operation

The write commands (`my-team`, `set-lineup`, `make-transfers`) talk to FPL's
**unofficial** authenticated API. It is undocumented, unversioned, and its
auth shape has already changed twice (2024, 2026/27). **Assume it will drift
again**: nothing in this repo hardcodes header or cookie names, and
`auth-check` is how you find out that the shape moved.

## 1. Capture credentials from Chrome devtools

1. Log in at https://fantasy.premierleague.com and open your team page
   (Pick Team).
2. Open devtools (Cmd+Opt+I) → **Network** tab → filter for `my-team`.
3. Reload the page and click the `my-team/{team_id}/` request.
4. Right-click it → **Copy** → **Copy as cURL**, and paste into a file in the
   repo root (`curl-request` and `*.curl` are git-ignored).
5. Import it:

```
uv run python -m fpl auth-import --curl-file curl-request
```

That writes `data/auth.json` (mode 0600, git-ignored), printing only the
source URL, key names, and value lengths. Delete the capture file afterwards —
it holds a plaintext bearer token. The command warns loudly if the capture
file is not git-ignored.

## 1a. Refreshing instead of re-capturing

A capture goes stale in **60 minutes** — that is the bearer's whole lifetime,
and you are already some way into it when you copy it. The `refresh_token`
cookie beside it lives for **months** (verified 2026-09-18: six). So a failed
`auth-check` right after a fresh import means the capture was *late*, not
malformed — do not debug the parse.

```
uv run python -m fpl auth-refresh              # mint a new bearer, rewrite data/auth.json
uv run python -m fpl auth-refresh --dry-run    # show where it would go, send nothing
```

Usually you will not need to run it at all: the write path refreshes itself.
A request refused with 401/403 triggers one refresh and one replay, so a
session that expires mid-cycle heals instead of ending the gameweek. The
refresh is **reactive only** — a working token is never spent, because each
refresh rotates the refresh token. Run `auth-refresh` by hand to check the
plumbing or to see the current expiry; re-capture only when the refresh token
itself has expired or been revoked (a browser logout revokes it).

The replay happens exactly once. A 401/403 is refused before it changes
anything, so replaying even a transfer POST cannot double-apply it — but a
second rejection surfaces rather than looping, and once a refresh has failed
it is not retried on later requests.

Everything is derived from the tokens already held, so nothing breaks when FPL
moves: the endpoint from the bearer's `iss` claim, the client id from the
client the **refresh token** was issued to. Those are two different clients —
FPL runs both in one PingOne environment, and presenting the bearer's client
id is rejected with `invalid_grant — Refresh token does not exist`. Override
either with `--token-endpoint` / `--client-id` if the shape drifts again.

The refresh token **rotates**: the server issues a new one and kills the old
on every successful call, so `auth-refresh` persists it immediately and an
older copy of `data/auth.json` is *not* a working fallback.

### Capture from a browser profile used only for this

A capture copies the browser's own refresh token, so the browser and
`data/auth.json` hold the same token. Whichever one refreshes first gets a new
token, and the other's copy stops working. Each time you browse the FPL site
after a capture, the browser may refresh and leave `data/auth.json` with a dead
token. The next `auth-check` then fails with `invalid_grant — Refresh token does
not exist`.

To avoid this, capture from a browser profile you use for nothing else:

1. Create a new Chrome profile (profile icon → **Add**), named e.g. `fpl-capture`.
2. Log in to FPL in that profile only, and capture as in §1.
3. Close the profile and leave it closed. Do not open FPL in it again, and do
   not log out — logging out also kills the token.
4. Use your everyday profile or the app for normal FPL browsing. That session
   has its own tokens and does not affect `data/auth.json`.

From then on `data/auth.json` is the only thing that refreshes its token, so
it stays valid for the refresh token's full lifetime. When it does expire,
capture again from the same profile.

The destination is allow-listed to `premierleague.com` and `pingone.eu`
(`ALLOWED_ENDPOINT_DOMAINS` in `fpl/refresh.py`). The endpoint is read from an
unverified JWT claim, so it is untrusted input to a request carrying a
months-long credential; widen that list deliberately or not at all.

`auth-import` is the fast path. Editing `data/auth.json` by hand — copy
`data/auth.example.json` and paste values from devtools — is the fallback when
"Copy as cURL" is unavailable or the capture will not parse.

### What the 2026/27 session looks like

| Kind | Names |
|---|---|
| Auth headers | `x-api-authorization` (Bearer JWT), `x-api-language` |
| Browser fingerprint headers | `user-agent`, `accept`, `accept-language`, `referer`, `origin`, `priority`, `cache-control`, `pragma`, `sec-ch-ua*`, `sec-fetch-*` |
| Session cookies | `datadome`, `cf_clearance` (Cloudflare), `global_sso_id`, `pl_guest_id`, `req_language` |
| Analytics cookies | `AMCV_*`, `kndctr_*`, `s_nr` — kept verbatim; harmless, and dropping them changes the fingerprint |

`pl_profile` is **gone** — it was the 2024 shape. If you find it in an old
`data/auth.json`, re-capture.

`auth-import` drops two classes of header:

- **Transport** — `cookie` (split into the cookies map instead),
  `content-length`, `host`, `connection`, `accept-encoding`, `content-type`,
  `te`, `trailer`, `transfer-encoding`, `upgrade`. requests/urllib3 must own
  these per request; a replayed value contradicts the actual request.
- **Per-request tracing** — `baggage` and `sentry-trace`. These carry a single
  request's Sentry trace id. Replaying one capture's trace id on every
  subsequent call is wrong, and a frozen trace id is a fingerprint.

HTTP/2 pseudo-headers (`:authority`, `:method`, `:path`, `:scheme`) are
dropped too — they are not headers.

The schema itself stays data-driven: **whatever** headers and cookies the file
contains are injected verbatim on every request. If FPL changes its auth shape
again, capture the new request the same way — no code change needed.

## 2. Verify the session

```
uv run python -m fpl auth-check --gw N [--team-id <id>]
```

The pre-flight. It reports which credential keys are loaded (names and value
lengths only, never values), then performs one authenticated `my-team` read.

| Exit | Meaning |
|---|---|
| 0 | `PASS` — prints entry id, squad size, free transfers, the money lines (below), available chips |
| 1 | `FAIL` — session expired (401/403), another HTTP/network error, missing `data/auth.json`, or a null `team_id` |

Because the exit code is meaningful, it gates a shell cycle:

```
uv run python -m fpl auth-check --gw 5 || echo "re-capture credentials"
```

An informational warning appears when no `authorization`-like header is
present. It is advice, not a gate — the schema is data-driven, so an
unfamiliar header name may still be the right one.

`team_id` defaults from `data/entry.json` when `--team-id` is omitted.
`uv run python -m fpl my-team --gw N` remains the fuller read: the squad table
with per-player sell prices.

Both commands print the same labelled money lines. Only `budget` is what a
wildcard or rebuild can spend, and it is what STATE `team_value` records:

| Line | Basis |
|---|---|
| `sell_sum` | sum of per-player selling prices |
| `bank` | cash in the bank |
| `budget` | `sell_sum + bank` |
| `market_sum` | sum of `now_cost` from the cached bootstrap (`n/a` when none is cached) |
| `api_value` | the API's `transfers.value`: market basis, never selling prices |

On PASS, `auth-check` also writes `data/executor/gw{N}/sell-prices.json` (the
sell file): the selling and purchase prices, bank and free transfers from that
read, nothing else. An earlier one is archived. It prints the path on a
`sell file:` line, and `objective --sell-file` grades on it. When `my-team`
states no bank, it prints `sell file: not written (…)` instead.

## 3. Token expiry and shape drift

Browser sessions expire (typically after weeks), but `datadome` and
`cf_clearance` rotate much faster — days, sometimes hours. On any 401/403 the
CLI prints:

> session expired — re-copy credentials from browser devtools (see docs/api-write.md)

Repeat step 1. Credential values are never printed, logged, or written
anywhere by the tooling — the error is always this generic message.

The data collector runs `auth-check` at the start of each gameweek cycle, so an
expired session surfaces hours before the deadline, not at the executor step. A `FAIL` that persists after a
fresh capture means the auth shape itself moved: compare the live request's
headers and cookies against the table above and update
`data/auth.example.json` and this section.

## 4. Dry-run first, `--apply` to execute

Both write commands default to a **dry run**: they print the exact payload
that would be POSTed and send nothing.

- `set-lineup` (XI, captain, vice, bench order, optional chip) is reversible
  until the deadline, so running it with `--apply` needs no extra ceremony.
- `make-transfers` is **irreversible** and can burn points, so `--apply`
  needs the user's approval of the exact transfers. The dry run prints one
  line per transfer and a **transfer id**:

  ```
  transfer: Scott (69) → Schade (94), sell £6.0m, buy £6.2m
  …
  transfer id: 3f9c0a1b2d4e
  ```

  The id is a hash of the entry, the gameweek, each transfer's out/in pair
  with its selling and purchase price, and the chip. A price that moves
  between the dry run and `--apply` therefore changes the id: the apply
  refuses, and the new prices need a fresh dry run and a fresh approval. The
  user approves that id;
  the executor then runs
  `make-transfers --apply --approve <transfer id>`. Without `--approve`, or
  with an id that does not match the payload about to be sent, the command
  refuses and sends nothing — the transfers changed since approval, so they
  need a fresh dry run and a fresh approval. `--approve` is not needed when
  the transfers are already in place. Nothing in the system auto-applies
  transfers.

The `set-lineup` dry run prints, after the payload, the captain and vice and
the bench by name, then the changes from the current lineup:

```
captain: Haaland (411), vice: Mbeumo (427)
bench: Dubravka (497), Thiago (106), Richards (202), Shaw (423)
changes from the current lineup:
  position 2: expected element 229, found 4
```

### Order: transfers, then the lineup

A lineup may only name players the entry owns, so a plan's incoming players
must land before the XI referencing them can be set. `set-lineup` reads the
live squad first and refuses with `lineup names N player(s) not in the squad`
rather than letting the server reject the whole payload for an opaque reason.

Run `make-transfers` first every gameweek, including ones with no transfers —
the diff comes back empty, it prints "already applied" and sends nothing. If
the user declines the transfers, the lineup step is blocked too whenever the
plan's XI depends on them; that is a reported outcome, not a bug to route
around.

### Chip routing

The site plays bench boost and triple captain when saving the lineup, and
wildcard and free hit when confirming transfers. A chip sent to the other
endpoint is accepted and never activates, so each command carries the plan's
single `chip` only when it owns it:

| `chip` | `make-transfers` sends | `set-lineup` sends |
|---|---|---|
| `null` | `null` | `null` |
| `bboost`, `3xc` | `null` + a `note:` | the chip |
| `wildcard`, `freehit` | the chip | `null` + a `note:` |

An unrecognised chip name refuses rather than being dropped — a silently
omitted chip is indistinguishable from a write that played it. A transfer chip
on a gameweek with no transfers left to make also refuses, because the POST
that would activate it never happens; it is allowed only when the chip is
already active, which is what re-running an applied gameweek looks like.
`apply_transfers` and `apply_lineup` both verify after writing that the chip
came back active.

### When the chip is already active

A command that still has something to change sends the plan's chip again. How
FPL answers that is **not known**: no audit record shows a second POST of
either kind in a chip week. Leaving the chip out instead might cancel it.

`--refuse-active-chip`, on both write commands, sends nothing in that case. It
refuses, dry run included, when `my-team` shows a chip that the command
activates as `active`, or lists the plan's chip without a status, and names
the captain, vice, slots or players to change on the website. A run with
nothing left to change still prints "already applied". Only the late pass's
chip-week steps pass the option, and those are off by default
(agents/late-check.md § Chip-week steps).

What would settle it, observed in the browser in a chip week whose chip is
active, with devtools open on the Network tab:

- Lineup: swap two bench players and save. Read the `chip` value sent, the
  response, and whether `auth-check` still prints the chip as `(active)`.
- Transfers: make one more transfer you want anyway. Read the points cost shown
  before confirming, the `chip` value sent, and later `event_transfers_cost`
  in the round's `picks` file.

When a command plays a chip, or any chip is active afterwards, the audit
record of its `--apply` keeps what `my-team` read back: `chips_after` (name and status) and
`transfers_after` (limit, made, cost, status).

A lineup POST with `chip: null` did not cancel the active wildcard in GW8 or
the free hit in GW14 (data/executor, and `active_chip` in the later `picks`
files).

Payload sources, in order of preference:

| Flag | Source | Notes |
|---|---|---|
| `--from-plan data/decisions/gw{N}/plan.json` | the execution plan | **the default path.** Carries picks, chip and planned prices. Refuses if `schema_version` is not 1 or the plan's `gw` is not `--gw` |
| `--from-final data/decisions/gw{N}/final.md` | the STATE block's `picks:` list | fallback for a gameweek with no plan. No chip, no drift check |
| `--picks`/`--captain`/`--vice`, `--out`/`--in` | explicit ids | manual override |

`--from-plan` and `--from-final` are mutually exclusive. In both cases
transfers are computed as the diff between the *current live squad* and the
target 15 — that is what makes the command idempotent and safe to re-run.
`--chip` may only restate what the plan already says; a contradiction refuses.

Build the plan first (local-only, no network, no credentials):

```
uv run python -m fpl plan --gw N --out data/decisions/gw{N}/plan.json
```

## 4b. Prices: the one place plan.json is deliberately not authoritative

plan.json is the single source for everything a POST needs — element ids,
slots, captain, chip — with two exceptions, marked in the file by
`"price_resolution": "live"`:

| Field | Why it cannot be frozen |
|---|---|
| `selling_price` (always `null`) | The sell price is per-entry, not per-player: it encodes your own purchase price and FPL's 50%-of-profit rounding rule. It exists only in the authenticated `my-team` read. A number copied into a plan file would be wrong for anyone, and wrong for you the moment a price moves |
| `purchase_price_at_plan` | Bootstrap's `now_cost` changes overnight. The value in the plan is a snapshot taken when the plan was built, for audit, not for posting |

So every `make-transfers` run that has transfers to make — the dry run and
`--apply` alike — re-resolves both: selling price from `my-team`, purchase
price from a bootstrap it fetches from the public API at that moment. The
plan's numbers are only used to detect movement.

The fresh bootstrap goes through the same fetch path as the `bootstrap`
command: it is validated, saved as data/raw/gw{N}/bootstrap.json, and the copy
it replaces is archived. The fetch refuses when the fresh copy shows the
deadline passed, so a past gameweek keeps its pre-deadline snapshot. When the
fetch fails, the command refuses and sends nothing; it never falls back to the
saved copy. A run with nothing left to transfer ("already applied") fetches
nothing.

- **Warn** when a live purchase price differs from `purchase_price_at_plan`:
  `price drift: element 68 planned at £6.0m, now £6.2m`. Informational; the
  dry run still prints the payload.
- **Refuse** when the live prices no longer fit the bank. The message names
  the shortfall and both totals. The refused run has already saved the fresh
  bootstrap; re-plan against it, then retry — never edit the plan by hand to
  make the arithmetic work.

The bank gate only applies on the `--from-plan` path, where a planned price
exists to compare against. Explicit `--out`/`--in` stays the operator's call,
with the FPL server as the authority.

## 5. Guard rails

- **Deadline gate**: writes refuse when the GW deadline (from the cached
  bootstrap) has passed, or is under 30 minutes away. `--force-deadline`
  overrides the 30-minute margin only — never a passed deadline.
- **Idempotency**: if the requested state is already live, the command prints
  "already applied" and sends nothing.
- **Verify-after-write**: after every `--apply` the squad is re-read and
  compared against the intent; a mismatch exits non-zero.
- **No POST retries**: retries are pinned to GET — a retried POST could
  double-apply a transfer.
- **Audit trail**: every `--apply` writes a timestamped record (payload +
  verification result, never credentials) under `data/executor/gw{N}/`.
  Authenticated responses are never cached into `data/raw/`; the sell file
  (§2) is the one other record kept from a `my-team` read.
- **Run log**: every `auth-check`, `make-transfers` and `set-lineup` run
  appends one JSON line to `data/executor/gw{N}/runs.jsonl`, whatever the
  outcome: `pass`/`fail` for auth-check; `dry-run`, `already-applied`,
  `applied`, `refused` (any error before a POST), `verify-failed` or `error`
  (a failure after a POST was attempted) for the write commands. Each line
  carries the printed result or error line, the plan path and its sha256, the
  transfer id and the audit path. The CLI appends; nothing rewrites it. A
  declined transfer shows as a dry-run line with no applied line after it.
- **Selling prices** always come from the authenticated `my-team` read;
  bootstrap's `now_cost` is the buy price, not ours.

## 6. The fake server (evaluations only)

The agent evaluations run the real CLI with nothing reaching FPL. In replay
mode (`FPL_REPLAY_DIR` set, see `fpl/replay.py`), a `fake-server.json` in the
replay directory switches the write commands to a stateful fake
(`fpl/fake_server.py`): it answers `my-team` from that state, applies
transfer and lineup POSTs to it, and logs every POST to `posts.jsonl` beside
it. It can play an expired session or a failed refresh, and can accept a POST
while ignoring it, so verify-after-write fails as it would against a server
that dropped the request.

Every write command then prints `FAKE SERVER — nothing is sent to FPL (<dir>)`
to stderr, run-log lines carry `"fake_server": true`, and `auth-refresh`
refuses. Never set `FPL_REPLAY_DIR` outside an evaluation: a write would
appear to succeed while FPL saw nothing.
