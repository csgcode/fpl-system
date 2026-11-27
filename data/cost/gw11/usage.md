# GW11 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 11 |
| Session | `180951ef-e3e9-46a5-80b3-ede342108600` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-11-20T11:00:23Z |
| End (exclusive, UTC) | 2026-11-20T11:30:55Z |
| Claude Code versions | 2.1.329 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 159 |
| Agent threads (incl. orchestrator) | 16 |
| Tool calls | 160 |
| First → last call | 2026-11-20T11:00:28.518Z → 2026-11-20T11:28:37.759Z |
| Wall-clock minutes | 28.2 |
| Active minutes (gaps capped at 5) | 27.7 |
| Input tokens (uncached) | 352 |
| Cache write 5m / 1h | 1,285,931 / 98,053 |
| Cache read | 13,223,538 |
| Output tokens | 205,176 |
| of which thinking | 75,123 |
| Peak context (one call) | 142,951 |
| Cache hit ratio | 0.905 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 6.71 / 2.33 / 4.66 |
| **Cost $ total** | **13.70** |
| Uncached-equivalent $ | 65.80 |
| Saved by caching $ | 52.10 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 26 | 52 | 252,830 | 2,398,462 | 41,259 | 4.66 |
| claude-haiku-5-5 | 30 | 60 | 363,341 | 1,663,109 | 13,581 | 0.07 |
| claude-opus-5-5 | 103 | 240 | 767,813 | 9,161,967 | 150,336 | 8.97 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 37 | 28.2 | 130,130 | 17,199 | 1.89 |
| usage-collector | 1 | claude-haiku-5-5 | 3 | 0.2 | 67,877 | 2,379 | 0.01 |
| data-collector | 1 | claude-haiku-5-5 | 8 | 0.7 | 74,817 | 4,038 | 0.01 |
| retro-analyst | 1 | claude-opus-5-5 | 6 | 2.6 | 100,012 | 17,218 | 0.92 |
| fixture-analyst | 1 | claude-opus-5-5 | 8 | 2.0 | 117,535 | 14,549 | 0.91 |
| player-analyst | 4 | claude-opus-5-5 | 41 | 4.6 | 136,967 | 92,080 | 4.38 |
| squad-optimizer | 1 | claude-fable-5-2 | 16 | 4.3 | 142,951 | 25,222 | 2.74 |
| red-team-reviewer | 1 | claude-fable-5-2 | 10 | 2.7 | 129,738 | 16,037 | 1.92 |
| finalizer | 1 | claude-opus-5-5 | 11 | 1.4 | 103,256 | 9,290 | 0.87 |
| plan-builder | 1 | claude-haiku-5-5 | 4 | 0.1 | 68,174 | 1,573 | 0.01 |
| team-executor | 2 | claude-haiku-5-5 | 11 | 6.7 | 72,651 | 4,510 | 0.02 |
| other | 1 | claude-haiku-5-5 | 4 | 0.2 | 67,771 | 1,081 | 0.01 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 37 | 28.2 | 130,130 | 17,199 | 1.89 |
| 2026-11-20T11:00:48.001Z | GW11 auth pre-flight | other | haiku → claude-haiku-5-5 | 4 | 0.2 | 67,771 | 1,081 | 0.01 |
| 2026-11-20T11:01:10.178Z | GW11 data collection | data-collector | haiku → claude-haiku-5-5 | 8 | 0.7 | 74,817 | 4,038 | 0.01 |
| 2026-11-20T11:02:03.830Z | GW10 retro analysis | retro-analyst | opus → claude-opus-5-5 | 6 | 2.6 | 100,012 | 17,218 | 0.92 |
| 2026-11-20T11:02:06.230Z | GW10 usage ledger | usage-collector | haiku → claude-haiku-5-5 | 3 | 0.2 | 67,877 | 2,379 | 0.01 |
| 2026-11-20T11:04:48.617Z | GW11 fixture analysis | fixture-analyst | opus → claude-opus-5-5 | 8 | 2.0 | 117,535 | 14,549 | 0.91 |
| 2026-11-20T11:07:06.800Z | GW11 player analysis GKP | player-analyst | opus → claude-opus-5-5 | 11 | 2.0 | 94,433 | 13,188 | 0.80 |
| 2026-11-20T11:07:10.403Z | GW11 player analysis DEF | player-analyst | opus → claude-opus-5-5 | 9 | 3.6 | 118,482 | 25,686 | 1.16 |
| 2026-11-20T11:07:13.954Z | GW11 player analysis MID | player-analyst | opus → claude-opus-5-5 | 12 | 4.6 | 136,967 | 34,305 | 1.51 |
| 2026-11-20T11:07:17.456Z | GW11 player analysis FWD | player-analyst | opus → claude-opus-5-5 | 9 | 2.7 | 98,364 | 18,901 | 0.90 |
| 2026-11-20T11:12:18.111Z | GW11 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 16 | 4.3 | 142,951 | 25,222 | 2.74 |
| 2026-11-20T11:16:47.616Z | GW11 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 10 | 2.7 | 129,738 | 16,037 | 1.92 |
| 2026-11-20T11:19:38.712Z | GW11 finalizer | finalizer | opus → claude-opus-5-5 | 11 | 1.4 | 103,256 | 9,290 | 0.87 |
| 2026-11-20T11:21:09.739Z | GW11 plan builder | plan-builder | haiku → claude-haiku-5-5 | 4 | 0.1 | 68,174 | 1,573 | 0.01 |
| 2026-11-20T11:21:37.996Z | GW11 executor dry-run | team-executor | haiku → claude-haiku-5-5 | 4 | 0.2 | 72,651 | 1,814 | 0.01 |
| 2026-11-20T11:27:49.649Z | GW11 executor apply | team-executor | haiku → claude-haiku-5-5 | 7 | 0.5 | 71,628 | 2,696 | 0.01 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-11-20T11:00:23Z | human | run the fpl for next GW - but first check the auth and setup tokens, check the auth before starting with GW |
| 2026-11-20T11:09:23Z | notification | <task-notification> <task-id>abf37ec4cb83e2551</task-id> <tool-use-id>toolu_019hpdVeiiTX8dr9BHfF5bdx</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-20T11:10:07Z | notification | <task-notification> <task-id>a15e2a5aeb310092a</task-id> <tool-use-id>toolu_01SmN8Qg3B748KxD7ZGezoJP</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-20T11:11:10Z | notification | <task-notification> <task-id>a502ea6a03c311116</task-id> <tool-use-id>toolu_015sigiRmpuNAv51S9z8YTH3</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-20T11:22:02Z | notification | <task-notification> <task-id>ae52a4953b6c7ab12</task-id> <tool-use-id>toolu_013aVxMc5YJty64GUPQ3N1PP</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-11-20T11:27:16Z | human | continue |
| 2026-11-20T11:27:44Z | human | transfer approved. |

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
