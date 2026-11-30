# GW12 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 12 |
| Session | `c8411708-2bc7-4158-b8dd-d2e4b187f94f` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-11-27T13:14:12Z |
| End (exclusive, UTC) | 2026-11-27T13:38:22Z |
| Claude Code versions | 2.1.332 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 166 |
| Agent threads (incl. orchestrator) | 14 |
| Tool calls | 168 |
| First → last call | 2026-11-27T13:14:14.237Z → 2026-11-27T13:35:37.333Z |
| Wall-clock minutes | 21.4 |
| Active minutes (gaps capped at 5) | 21.4 |
| Input tokens (uncached) | 362 |
| Cache write 5m / 1h | 1,244,928 / 106,997 |
| Cache read | 15,232,852 |
| Output tokens | 203,311 |
| of which thinking | 68,686 |
| Peak context (one call) | 168,509 |
| Cache hit ratio | 0.918 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 7.07 / 2.71 / 4.89 |
| **Cost $ total** | **14.67** |
| Uncached-equivalent $ | 76.42 |
| Saved by caching $ | 61.74 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 28 | 58 | 273,263 | 3,017,744 | 50,492 | 5.36 |
| claude-haiku-5-5 | 28 | 56 | 283,043 | 1,763,517 | 9,406 | 0.06 |
| claude-opus-5-5 | 110 | 248 | 795,619 | 10,451,591 | 143,413 | 9.26 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 44 | 21.4 | 140,480 | 20,352 | 2.23 |
| usage-collector | 1 | claude-haiku-5-5 | 5 | 0.2 | 74,782 | 1,478 | 0.01 |
| data-collector | 1 | claude-haiku-5-5 | 14 | 0.8 | 79,063 | 3,644 | 0.02 |
| retro-analyst | 1 | claude-opus-5-5 | 6 | 2.0 | 101,282 | 13,452 | 0.86 |
| fixture-analyst | 1 | claude-opus-5-5 | 9 | 2.1 | 110,032 | 14,365 | 0.89 |
| squad-optimizer | 1 | claude-fable-5-2 | 20 | 5.8 | 168,509 | 33,255 | 3.48 |
| red-team-reviewer | 1 | claude-fable-5-2 | 8 | 3.0 | 124,667 | 17,237 | 1.88 |
| finalizer | 1 | claude-opus-5-5 | 11 | 1.1 | 103,748 | 7,872 | 0.85 |
| plan-builder | 1 | claude-haiku-5-5 | 3 | 0.1 | 71,226 | 1,267 | 0.01 |
| team-executor | 1 | claude-haiku-5-5 | 6 | 0.3 | 77,912 | 3,017 | 0.01 |
| other | 4 | claude-opus-5-5 | 40 | 4.4 | 138,390 | 87,372 | 4.43 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 44 | 21.4 | 140,480 | 20,352 | 2.23 |
| 2026-11-27T13:14:27.363Z | GW12 data collector | data-collector | haiku → claude-haiku-5-5 | 14 | 0.8 | 79,063 | 3,644 | 0.02 |
| 2026-11-27T13:14:29.075Z | GW11 usage ledger | usage-collector | haiku → claude-haiku-5-5 | 5 | 0.2 | 74,782 | 1,478 | 0.01 |
| 2026-11-27T13:15:24.805Z | GW11 retro analyst | retro-analyst | opus → claude-opus-5-5 | 6 | 2.0 | 101,282 | 13,452 | 0.86 |
| 2026-11-27T13:17:30.600Z | GW12 fixture analyst | fixture-analyst | opus → claude-opus-5-5 | 9 | 2.1 | 110,032 | 14,365 | 0.89 |
| 2026-11-27T13:19:42.800Z | GW12 player analyst GKP | other | opus → claude-opus-5-5 | 8 | 1.5 | 97,726 | 11,236 | 0.73 |
| 2026-11-27T13:19:46.215Z | GW12 player analyst DEF | other | opus → claude-opus-5-5 | 13 | 4.4 | 138,390 | 33,572 | 1.53 |
| 2026-11-27T13:19:49.359Z | GW12 player analyst MID | other | opus → claude-opus-5-5 | 10 | 3.5 | 132,705 | 25,320 | 1.26 |
| 2026-11-27T13:19:52.117Z | GW12 player analyst FWD | other | opus → claude-opus-5-5 | 9 | 2.2 | 104,298 | 17,244 | 0.91 |
| 2026-11-27T13:24:25.451Z | GW12 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 20 | 5.8 | 168,509 | 33,255 | 3.48 |
| 2026-11-27T13:30:05.938Z | GW12 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 8 | 3.0 | 124,667 | 17,237 | 1.88 |
| 2026-11-27T13:33:13.897Z | GW12 finalizer | finalizer | opus → claude-opus-5-5 | 11 | 1.1 | 103,748 | 7,872 | 0.85 |
| 2026-11-27T13:34:29.867Z | GW12 plan builder | plan-builder | haiku → claude-haiku-5-5 | 3 | 0.1 | 71,226 | 1,267 | 0.01 |
| 2026-11-27T13:34:50.674Z | GW12 team executor | team-executor | haiku → claude-haiku-5-5 | 6 | 0.3 | 77,912 | 3,017 | 0.01 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-11-27T13:14:12Z | human | kick off the next gameweeek cycle. auth updateds |
| 2026-11-27T13:21:31Z | notification | <task-notification> <task-id>a8658f173833700f6</task-id> <tool-use-id>toolu_01DogV6iGQx1Y9GJguKX8J1A</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-27T13:22:22Z | notification | <task-notification> <task-id>a215d761132275eb2</task-id> <tool-use-id>toolu_01B5DnsooNhvffEVK8xJC6Ld</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-27T13:23:27Z | notification | <task-notification> <task-id>a498c3cf59a9943f9</task-id> <tool-use-id>toolu_012sVxA6jJm4buCg4hByEMEL</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-27T13:29:21Z | human | I had recaptured the curl request, did you extract the login from curl, and failed? |
| 2026-11-27T13:30:20Z | notification | <task-notification> <task-id>a6d8abe61896a1bd6</task-id> <tool-use-id>toolu_01Xo4jehtNyMdHHRpbszsFAJ</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |

## 7. Pricing and method

Anthropic list price, USD per 1M tokens, as of 2026-11-06.

| Model | Input | Output | Cache write 5m | Cache write 1h | Cache read |
|---|---|---|---|---|---|
| claude-fable-5 | 10.0 | 50.0 | 12.5 | 20.0 | 1.0 |
| claude-fable-5-1 | 10.0 | 50.0 | 12.5 | 20.0 | 0.25 |
| claude-fable-5-2 | 8.0 | 40.0 | 10.0 | 16.0 | 0.2 |
| claude-haiku-4-5 | 1.0 | 5.0 | 1.25 | 2.0 | 0.1 |
| claude-haiku-5-5 | 0.1 | 0.5 | 0.125 | 0.2 | 0.01 |
| claude-opus-5 | 5.0 | 25.0 | 6.25 | 10.0 | 0.5 |
| claude-opus-5-5 | 4.0 | 20.0 | 5.0 | 8.0 | 0.2 |
| claude-sonnet-5 | 2.0 | 10.0 | 2.5 | 4.0 | 0.2 |
| claude-sonnet-5-5 | 2.0 | 10.0 | 2.5 | 4.0 | 0.1 |
| claude-haiku-5-5 (prompt > 100,000 tokens) | 0.5 | 2.5 | 0.625 | 1.0 | 0.05 |

- A call's prompt is its input + cache read + cache write tokens; a call over a model's long-prompt threshold pays that row's rates on every token.
- Costs are API list-price equivalents; a subscription is not billed at these rates.
- One row per API call (message id). Claude Code writes one transcript line per content block; output tokens are the max across a call's lines.
- Subagent calls belong to the window in which the orchestrator spawned them.
- `/compact` summarisation calls are not logged in transcripts and are not counted.
- Cache hit ratio = cache read ÷ (input + cache read + cache write).
- Uncached-equivalent prices every context token at the input rate; the difference is what prompt caching saved.
