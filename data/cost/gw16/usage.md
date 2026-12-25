# GW16 — Claude Code usage

## 1. Window

| Field | Value |
|---|---|
| Gameweek | 16 |
| Session | `8c4c5199-e3a5-4ee2-87ce-1b0aa0997879` |
| Transcripts root | `~/.claude/projects/-Users-gokul-Dev-Personal-fpl-system` |
| Start (inclusive, UTC) | 2026-12-18T09:18:33Z |
| End (exclusive, UTC) | 2026-12-18T10:03:17Z |
| Claude Code versions | 2.1.352 |
| Models | claude-fable-5-2, claude-haiku-5-5, claude-opus-5-5 |

## 2. Totals

| Metric | Value |
|---|---|
| API calls | 167 |
| Agent threads (incl. orchestrator) | 15 |
| Tool calls | 166 |
| First → last call | 2026-12-18T09:18:35.633Z → 2026-12-18T09:56:49.794Z |
| Wall-clock minutes | 38.2 |
| Active minutes (gaps capped at 5) | 34.9 |
| Input tokens (uncached) | 336 |
| Cache write 5m / 1h | 1,537,361 / 119,646 |
| Cache read | 15,160,362 |
| Output tokens | 217,820 |
| of which thinking | 89,736 |
| Peak context (one call) | 161,857 |
| Cache hit ratio | 0.901 |
| Cost $ (input / cache write / cache read / output) | 0.00 / 9.26 / 2.72 / 5.28 |
| **Cost $ total** | **17.26** |
| Uncached-equivalent $ | 78.98 |
| Saved by caching $ | 61.72 |

## 3. By model

| Model | Calls | Input | Cache write | Cache read | Output | Cost $ |
|---|---|---|---|---|---|---|
| claude-fable-5-2 | 30 | 60 | 453,877 | 3,068,752 | 56,601 | 7.42 |
| claude-haiku-5-5 | 27 | 54 | 340,027 | 1,623,696 | 10,785 | 0.06 |
| claude-opus-5-5 | 110 | 222 | 863,103 | 10,467,914 | 150,434 | 9.78 |

## 4. By stage

| Stage | Agents | Models | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|
| orchestrator | 1 | claude-opus-5-5 | 38 | 38.2 | 144,169 | 18,541 | 2.16 |
| usage-collector | 1 | claude-haiku-5-5 | 5 | 0.2 | 74,264 | 1,260 | 0.01 |
| data-collector | 1 | claude-haiku-5-5 | 8 | 1.1 | 80,469 | 4,399 | 0.02 |
| retro-analyst | 1 | claude-opus-5-5 | 8 | 2.8 | 110,026 | 19,122 | 1.05 |
| fixture-analyst | 1 | claude-opus-5-5 | 10 | 2.7 | 125,124 | 20,611 | 1.15 |
| squad-optimizer | 1 | claude-fable-5-2 | 16 | 5.9 | 149,762 | 26,858 | 2.91 |
| red-team-reviewer | 1 | claude-fable-5-2 | 14 | 13.4 | 161,857 | 29,743 | 4.51 |
| finalizer | 1 | claude-opus-5-5 | 14 | 1.3 | 112,133 | 9,480 | 0.99 |
| plan-builder | 1 | claude-haiku-5-5 | 5 | 0.2 | 73,991 | 1,789 | 0.01 |
| team-executor | 2 | claude-haiku-5-5 | 9 | 1.4 | 77,616 | 3,337 | 0.02 |
| other | 4 | claude-opus-5-5 | 40 | 4.3 | 146,249 | 82,680 | 4.43 |

## 5. By agent

Spawn order; the orchestrator first.

| Spawned | Agent | Stage | Tier → model | Calls | Wall min | Peak context | Output | Cost $ |
|---|---|---|---|---|---|---|---|---|
| - | orchestrator | orchestrator | main → claude-opus-5-5 | 38 | 38.2 | 144,169 | 18,541 | 2.16 |
| 2026-12-18T09:18:45.361Z | GW16 data collector | data-collector | haiku → claude-haiku-5-5 | 8 | 1.1 | 80,469 | 4,399 | 0.02 |
| 2026-12-18T09:20:01.722Z | GW15 retro analysis | retro-analyst | opus → claude-opus-5-5 | 8 | 2.8 | 110,026 | 19,122 | 1.05 |
| 2026-12-18T09:20:03.834Z | GW15 usage ledger | usage-collector | haiku → claude-haiku-5-5 | 5 | 0.2 | 74,264 | 1,260 | 0.01 |
| 2026-12-18T09:22:55.814Z | GW16 fixture analysis | fixture-analyst | opus → claude-opus-5-5 | 10 | 2.7 | 125,124 | 20,611 | 1.15 |
| 2026-12-18T09:25:46.393Z | GW16 player analyst GKP | other | opus → claude-opus-5-5 | 6 | 1.1 | 91,120 | 8,120 | 0.63 |
| 2026-12-18T09:25:49.498Z | GW16 player analyst DEF | other | opus → claude-opus-5-5 | 10 | 3.0 | 123,417 | 23,469 | 1.20 |
| 2026-12-18T09:25:52.596Z | GW16 player analyst MID | other | opus → claude-opus-5-5 | 12 | 4.3 | 146,249 | 31,749 | 1.55 |
| 2026-12-18T09:25:55.651Z | GW16 player analyst FWD | other | opus → claude-opus-5-5 | 12 | 2.5 | 105,762 | 19,342 | 1.04 |
| 2026-12-18T09:30:22.919Z | GW16 squad optimizer | squad-optimizer | fable → claude-fable-5-2 | 16 | 5.9 | 149,762 | 26,858 | 2.91 |
| 2026-12-18T09:36:29.661Z | GW16 red-team review | red-team-reviewer | fable → claude-fable-5-2 | 14 | 13.4 | 161,857 | 29,743 | 4.51 |
| 2026-12-18T09:52:55.920Z | GW16 finalizer | finalizer | opus → claude-opus-5-5 | 14 | 1.3 | 112,133 | 9,480 | 0.99 |
| 2026-12-18T09:54:20.331Z | GW16 plan builder | plan-builder | haiku → claude-haiku-5-5 | 5 | 0.2 | 73,991 | 1,789 | 0.01 |
| 2026-12-18T09:54:45.909Z | GW16 executor dry-run | team-executor | haiku → claude-haiku-5-5 | 4 | 0.2 | 77,616 | 1,568 | 0.01 |
| 2026-12-18T09:55:47.501Z | GW16 executor apply | team-executor | haiku → claude-haiku-5-5 | 5 | 0.4 | 75,982 | 1,769 | 0.01 |

## 6. Prompts in window

| Time | Kind | Text |
|---|---|---|
| 2026-12-18T09:18:33Z | human | check the auth and kick off the next GW cycle. I guess we still have time till deadline |
| 2026-12-18T09:20:21Z | notification | <task-notification> <task-id>a5ea2d014458cb359</task-id> <tool-use-id>toolu_01MKK6tCqTaY2GrzGKwjp5K2</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-18T09:27:03Z | notification | <task-notification> <task-id>a41780dda862df989</task-id> <tool-use-id>toolu_01M1yRiL6REaR4Ux6vD2Vtyu</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-18T09:28:41Z | notification | <task-notification> <task-id>a0acc43e38da9658c</task-id> <tool-use-id>toolu_01PdWbhUDvsjK7aeRAWKm95Q</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-18T09:29:11Z | notification | <task-notification> <task-id>a806401168916e937</task-id> <tool-use-id>toolu_01J5rGsvaizswvavVBuuPmig</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-18T09:55:06Z | notification | <task-notification> <task-id>a7993a751af20cbfc</task-id> <tool-use-id>toolu_019XgiycYtSXtAp4LkBEwHfM</tool-use-id> <output-file>/private/tmp/claude-501/-Users-… |
| 2026-12-18T09:55:42Z | human | approve f6fd589b7f00, apply the transfers and set the lineup |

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
