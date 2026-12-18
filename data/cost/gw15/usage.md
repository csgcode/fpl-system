# GW15 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 15 |
| Session | `f0301a16-f0b4-42dd-8e91-0129f2eeb511` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-12-11T13:52:41Z |
| End (exclusive, UTC) | 2026-12-11T15:03:24Z |
| Claude Code versions | 2.1.345 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 155 |
| Agent threads (incl. orchestrator) | 14 |
| Tool calls | 159 |
| First → last call | 2026-12-11T13:52:44.351Z → 2026-12-11T14:49:37.761Z |
| Wall-clock minutes | 56.9 |
| Active minutes (gaps capped at 5) | 26.5 |
| Input tokens (uncached) | 338 |
| Cache write 5m / 1h | 1,567,323 / 99,881 |
| Cache read | 13,032,418 |
| Output tokens | 190,482 |
| of which thinking | 70,974 |
| Peak context (one call) | 147,605 |
| Cache hit ratio | 0.887 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 8.52 / 2.32 / 4.33 |
| **Cost $ total** | **15.17** |
| Uncached-equivalent $ | 68.55 |
| Saved by caching $ | 53.38 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 29 | 58 | 255,741 | 2,849,462 | 35,143 | 4.53 |
| claude-haiku-5-5 | 25 | 50 | 286,590 | 1,508,470 | 9,193 | 0.06 |
| claude-opus-5-5 | 101 | 230 | 1,124,873 | 8,674,486 | 146,146 | 10.58 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 31 | 56.9 | 122,324 | 13,310 | 1.67 |
| usage-collector | 1 | claude-haiku-5-5 | 5 | 0.2 | 73,286 | 972 | 0.01 |
| data-collector | 1 | claude-haiku-5-5 | 8 | 1.0 | 79,638 | 4,777 | 0.02 |
| retro-analyst | 1 | claude-opus-5-5 | 7 | 2.6 | 108,030 | 17,551 | 0.99 |
| fixture-analyst | 1 | claude-opus-5-5 | 9 | 2.0 | 120,622 | 14,743 | 0.98 |
| squad-optimizer | 1 | claude-fable-5-2 | 21 | 4.2 | 147,605 | 23,138 | 2.83 |
| red-team-reviewer | 1 | claude-fable-5-2 | 8 | 2.0 | 122,124 | 12,005 | 1.70 |
| finalizer | 1 | claude-opus-5-5 | 16 | 1.6 | 117,205 | 10,665 | 1.08 |
| plan-builder | 1 | claude-haiku-5-5 | 4 | 0.1 | 71,726 | 887 | 0.01 |
| team-executor | 1 | claude-haiku-5-5 | 8 | 0.4 | 75,955 | 2,557 | 0.01 |
| other | 4 | claude-opus-5-5 | 38 | 40.8 | 140,476 | 89,877 | 5.86 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 31 | 56.9 | 122,324 | 13,310 | 1.67 |
| 2026-12-11T13:52:51.370Z | GW15 data collector | data-collector | haiku → claude-haiku-5-5 | 8 | 1.0 | 79,638 | 4,777 | 0.02 |
| 2026-12-11T13:52:53.123Z | GW14 usage ledger | usage-collector | haiku → claude-haiku-5-5 | 5 | 0.2 | 73,286 | 972 | 0.01 |
| 2026-12-11T13:54:03.927Z | GW14 retro analyst | retro-analyst | opus → claude-opus-5-5 | 7 | 2.6 | 108,030 | 17,551 | 0.99 |
| 2026-12-11T13:56:47.101Z | GW15 fixture analyst | fixture-analyst | opus → claude-opus-5-5 | 9 | 2.0 | 120,622 | 14,743 | 0.98 |
| 2026-12-11T13:58:55.919Z | GW15 player analyst GKP | other | opus → claude-opus-5-5 | 8 | 1.1 | 90,858 | 9,239 | 0.68 |
| 2026-12-11T13:58:58.419Z | GW15 player analyst DEF | other | opus → claude-opus-5-5 | 9 | 40.8 | 127,787 | 30,037 | 1.72 |
| 2026-12-11T13:59:00.922Z | GW15 player analyst MID | other | opus → claude-opus-5-5 | 10 | 40.7 | 140,476 | 30,350 | 1.94 |
| 2026-12-11T13:59:03.419Z | GW15 player analyst FWD | other | opus → claude-opus-5-5 | 11 | 38.1 | 106,797 | 20,251 | 1.51 |
| 2026-12-11T14:40:10.608Z | GW15 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 21 | 4.2 | 147,605 | 23,138 | 2.83 |
| 2026-12-11T14:44:33.475Z | GW15 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 8 | 2.0 | 122,124 | 12,005 | 1.70 |
| 2026-12-11T14:46:43.734Z | GW15 finalizer | finalizer | opus → claude-opus-5-5 | 16 | 1.6 | 117,205 | 10,665 | 1.08 |
| 2026-12-11T14:48:26.875Z | GW15 plan builder | plan-builder | haiku → claude-haiku-5-5 | 4 | 0.1 | 71,726 | 887 | 0.01 |
| 2026-12-11T14:48:40.127Z | GW15 team executor | team-executor | haiku → claude-haiku-5-5 | 8 | 0.4 | 75,955 | 2,557 | 0.01 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-12-11T13:52:41Z | human | kick off next GW |
| 2026-12-11T13:53:02Z | human | auth working? |
| 2026-12-11T13:53:08Z | notification | <task-notification> <task-id>a533e496b772273fa</task-id> <tool-use-id>toolu_01JuFds7SpTPRUNnF9f7cvxe</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-11T14:00:19Z | notification | <task-notification> <task-id>a672442d16834033d</task-id> <tool-use-id>toolu_01JojnThw1d1B6T5q49s6jcj</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-11T14:37:18Z | notification | <task-notification> <task-id>a89933bb1ed2015d1</task-id> <tool-use-id>toolu_01CfmxnT4pW57fTqrusdXFTV</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-11T14:39:54Z | notification | <task-notification> <task-id>a5ec381f8b412ad7d</task-id> <tool-use-id>toolu_01KMBQ9uph9LWFRSaQHX2JPr</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |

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
