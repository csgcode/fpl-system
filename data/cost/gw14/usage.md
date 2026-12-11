# GW14 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 14 |
| Session | `caaa4bf1-15f0-4daa-a3bd-5c84a16b852c` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-12-04T14:28:48Z |
| End (exclusive, UTC) | 2026-12-04T15:41:28Z |
| Claude Code versions | 2.1.336 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 175 |
| Agent threads (incl. orchestrator) | 15 |
| Tool calls | 177 |
| First → last call | 2026-12-04T14:28:52.292Z → 2026-12-04T15:37:01.594Z |
| Wall-clock minutes | 68.2 |
| Active minutes (gaps capped at 5) | 35.0 |
| Input tokens (uncached) | 386 |
| Cache write 5m / 1h | 1,380,864 / 110,307 |
| Cache read | 15,531,126 |
| Output tokens | 218,914 |
| of which thinking | 89,267 |
| Peak context (one call) | 152,418 |
| Cache hit ratio | 0.912 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 7.34 / 2.70 / 5.21 |
| **Cost $ total** | **15.25** |
| Uncached-equivalent $ | 77.77 |
| Saved by caching $ | 62.52 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 32 | 64 | 273,860 | 3,290,220 | 55,703 | 5.63 |
| claude-haiku-5-5 | 34 | 70 | 371,807 | 2,135,434 | 14,710 | 0.08 |
| claude-opus-5-5 | 109 | 252 | 845,504 | 10,105,472 | 148,501 | 9.55 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 41 | 68.2 | 136,081 | 18,492 | 2.12 |
| usage-collector | 1 | claude-haiku-5-5 | 6 | 0.4 | 74,514 | 2,206 | 0.01 |
| data-collector | 1 | claude-haiku-5-5 | 12 | 0.7 | 81,854 | 5,426 | 0.02 |
| retro-analyst | 1 | claude-opus-5-5 | 6 | 2.1 | 103,214 | 14,755 | 0.89 |
| fixture-analyst | 1 | claude-opus-5-5 | 9 | 2.0 | 112,415 | 13,702 | 0.91 |
| squad-optimizer | 1 | claude-fable-5-2 | 17 | 4.5 | 138,611 | 26,267 | 2.77 |
| red-team-reviewer | 1 | claude-fable-5-2 | 15 | 9.7 | 152,418 | 29,436 | 2.85 |
| finalizer | 1 | claude-opus-5-5 | 13 | 1.9 | 118,942 | 13,908 | 1.10 |
| plan-builder | 1 | claude-haiku-5-5 | 3 | 0.1 | 71,177 | 1,516 | 0.01 |
| team-executor | 2 | claude-haiku-5-5 | 13 | 39.2 | 79,401 | 5,562 | 0.03 |
| other | 4 | claude-opus-5-5 | 40 | 4.0 | 141,163 | 87,644 | 4.52 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 41 | 68.2 | 136,081 | 18,492 | 2.12 |
| 2026-12-04T14:29:04.282Z | GW14 data collector | data-collector | haiku → claude-haiku-5-5 | 12 | 0.7 | 81,854 | 5,426 | 0.02 |
| 2026-12-04T14:29:05.940Z | GW13 usage ledger | usage-collector | haiku → claude-haiku-5-5 | 6 | 0.4 | 74,514 | 2,206 | 0.01 |
| 2026-12-04T14:29:57.195Z | GW13 retro analyst | retro-analyst | opus → claude-opus-5-5 | 6 | 2.1 | 103,214 | 14,755 | 0.89 |
| 2026-12-04T14:32:11.312Z | GW14 fixture analyst | fixture-analyst | opus → claude-opus-5-5 | 9 | 2.0 | 112,415 | 13,702 | 0.91 |
| 2026-12-04T14:34:15.645Z | GW14 player analyst GKP | other | opus → claude-opus-5-5 | 10 | 1.2 | 90,280 | 7,902 | 0.69 |
| 2026-12-04T14:34:17.948Z | GW14 player analyst DEF | other | opus → claude-opus-5-5 | 10 | 4.0 | 130,690 | 29,795 | 1.37 |
| 2026-12-04T14:34:20.253Z | GW14 player analyst MID | other | opus → claude-opus-5-5 | 11 | 3.9 | 141,163 | 29,563 | 1.44 |
| 2026-12-04T14:34:22.500Z | GW14 player analyst FWD | other | opus → claude-opus-5-5 | 9 | 2.9 | 107,677 | 20,384 | 1.02 |
| 2026-12-04T14:38:37.102Z | GW14 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 17 | 4.5 | 138,611 | 26,267 | 2.77 |
| 2026-12-04T14:43:25.879Z | GW14 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 15 | 9.7 | 152,418 | 29,436 | 2.85 |
| 2026-12-04T14:53:37.665Z | GW14 finalizer | finalizer | opus → claude-opus-5-5 | 13 | 1.9 | 118,942 | 13,908 | 1.10 |
| 2026-12-04T14:55:38.493Z | GW14 plan builder | plan-builder | haiku → claude-haiku-5-5 | 3 | 0.1 | 71,177 | 1,516 | 0.01 |
| 2026-12-04T14:55:56.452Z | GW14 executor dry-run | team-executor | haiku → claude-haiku-5-5 | 6 | 0.3 | 78,728 | 2,483 | 0.01 |
| 2026-12-04T15:34:41.247Z | GW14 executor apply | team-executor | haiku → claude-haiku-5-5 | 7 | 0.4 | 79,401 | 3,079 | 0.02 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-12-04T14:28:48Z | human | auth in curl-req, kick off next GW |
| 2026-12-04T14:29:30Z | notification | <task-notification> <task-id>a2d687fe2334339e5</task-id> <tool-use-id>toolu_01XTZGHYmnAXEYvC9iytkwAC</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-04T14:35:35Z | notification | <task-notification> <task-id>af68fad4991c52887</task-id> <tool-use-id>toolu_018qsNt7qci96MqXQ8cmcnZj</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-04T14:37:20Z | notification | <task-notification> <task-id>ace3f113fa163bda1</task-id> <tool-use-id>toolu_01NYpD2wnK3TrFGB7vvVNVcb</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-04T14:38:29Z | notification | <task-notification> <task-id>a727a142ce9956c94</task-id> <tool-use-id>toolu_01YXowh9RcAfxijyWXZ9yTEr</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-04T15:34:36Z | human | approved. |
| 2026-12-04T15:36:30Z | human | branch commit on a gw branch and then merge and push? |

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
